"""Durable human-review lifecycle: approve, decline, information, isolation, idempotency."""

from __future__ import annotations

REVIEW_BODY = {
    "case_id": "SYN-042-REVIEW",
    "claim_id": "C-17",
    "question": "Review claim C-17 with a seeded verifier defect.",
    "claim_text": "Chest pain is a descendant of acute coronary syndrome.",
}


def _create_review_task(client, key: str) -> str:
    created = client.post(
        "/api/v1/tasks",
        json=REVIEW_BODY,
        headers={"Authorization": "Bearer local-analyst-token", "Idempotency-Key": key},
    )
    assert created.status_code == 200, created.text
    assert created.json()["status"] == "awaiting_review"
    return created.json()["task_id"]


def _pending_review_id(client) -> str:
    listing = client.get("/api/v1/reviews", headers={"Authorization": "Bearer local-reviewer-token"})
    assert listing.status_code == 200
    assert listing.json()["reviews"]
    interrupt = listing.json()["reviews"][0]["interrupt"]
    assert interrupt.get("allowed_decisions") == ["approve", "decline", "request_more_information"]
    assert "citation_ids" in interrupt
    return listing.json()["reviews"][0]["review_id"]


def test_approve_keeps_citations_and_completes(client) -> None:
    task_id = _create_review_task(client, "review-approve")
    review_id = _pending_review_id(client)
    decided = client.post(
        f"/api/v1/reviews/{review_id}/decision",
        json={"decision": "approve", "rationale": "Synthetic reviewer accepts the contradicted finding."},
        headers={"Authorization": "Bearer local-reviewer-token"},
    )
    assert decided.status_code == 200, decided.text
    task = client.get(f"/api/v1/tasks/{task_id}", headers={"Authorization": "Bearer local-analyst-token"})
    assert task.json()["status"] == "completed"
    assert task.json()["result"]["outcome"] == "contradicted"
    assert task.json()["result"]["citations"]


def test_decline_abstains_without_rewriting_assessment(client) -> None:
    task_id = _create_review_task(client, "review-decline")
    before = client.get(f"/api/v1/tasks/{task_id}", headers={"Authorization": "Bearer local-analyst-token"})
    original = before.json()["result"]["assessment"]
    review_id = _pending_review_id(client)
    decided = client.post(
        f"/api/v1/reviews/{review_id}/decision",
        json={"decision": "decline", "rationale": "Synthetic reviewer rejects the draft."},
        headers={"Authorization": "Bearer local-reviewer-token"},
    )
    assert decided.status_code == 200, decided.text
    after = client.get(f"/api/v1/tasks/{task_id}", headers={"Authorization": "Bearer local-analyst-token"})
    assert after.json()["status"] == "abstained"
    assert after.json()["result"]["outcome"] == "abstained"
    assert after.json()["result"]["assessment"]["status"] == original["status"]
    assert after.json()["result"]["citations"]


def test_request_more_information_does_not_complete(client) -> None:
    task_id = _create_review_task(client, "review-info")
    review_id = _pending_review_id(client)
    decided = client.post(
        f"/api/v1/reviews/{review_id}/decision",
        json={"decision": "request_more_information", "rationale": "Need the ACS overview passage locator."},
        headers={"Authorization": "Bearer local-reviewer-token"},
    )
    assert decided.status_code == 200, decided.text
    waiting = client.get(f"/api/v1/tasks/{task_id}", headers={"Authorization": "Bearer local-analyst-token"})
    assert waiting.json()["status"] == "awaiting_information"
    assert waiting.json()["result"]["outcome"] == "human_review_required"
    supplied = client.post(
        f"/api/v1/tasks/{task_id}/information",
        json={"information": "The ACS overview locator is section findings, passage ev-acs-overview."},
        headers={"Authorization": "Bearer local-analyst-token"},
    )
    assert supplied.status_code == 200, supplied.text
    assert supplied.json()["status"] in {"completed", "abstained"}


def test_owner_cannot_decide_review(client) -> None:
    _create_review_task(client, "review-owner-deny")
    review_id = _pending_review_id(client)
    denied = client.post(
        f"/api/v1/reviews/{review_id}/decision",
        json={"decision": "approve", "rationale": "Owner must not decide."},
        headers={"Authorization": "Bearer local-analyst-token"},
    )
    assert denied.status_code == 403


def test_duplicate_decision_is_conflict(client) -> None:
    _create_review_task(client, "review-dup")
    review_id = _pending_review_id(client)
    headers = {"Authorization": "Bearer local-reviewer-token"}
    first = client.post(
        f"/api/v1/reviews/{review_id}/decision",
        json={"decision": "approve", "rationale": "First synthetic decision."},
        headers=headers,
    )
    assert first.status_code == 200
    second = client.post(
        f"/api/v1/reviews/{review_id}/decision",
        json={"decision": "decline", "rationale": "Conflicting second decision."},
        headers=headers,
    )
    assert second.status_code == 409


def test_cross_tenant_information_is_404(client) -> None:
    task_id = _create_review_task(client, "review-tenant")
    review_id = _pending_review_id(client)
    client.post(
        f"/api/v1/reviews/{review_id}/decision",
        json={"decision": "request_more_information", "rationale": "Need locator."},
        headers={"Authorization": "Bearer local-reviewer-token"},
    )
    response = client.post(
        f"/api/v1/tasks/{task_id}/information",
        json={"information": "cross tenant attempt"},
        headers={"Authorization": "Bearer local-other-token"},
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "task not found"}


def test_resume_preserves_budget(client) -> None:
    task_id = _create_review_task(client, "review-budget")
    paused = client.get(
        f"/api/v1/tasks/{task_id}/trace",
        headers={"Authorization": "Bearer local-analyst-token"},
    )
    used = (paused.json().get("budget") or {}).get("tool_calls_used") or 0
    assert used > 0
    review_id = _pending_review_id(client)
    client.post(
        f"/api/v1/reviews/{review_id}/decision",
        json={"decision": "approve", "rationale": "Budget should not reset."},
        headers={"Authorization": "Bearer local-reviewer-token"},
    )
    resumed = client.get(
        f"/api/v1/tasks/{task_id}/trace",
        headers={"Authorization": "Bearer local-analyst-token"},
    )
    after = (resumed.json().get("budget") or {}).get("tool_calls_used") or 0
    assert after >= used
