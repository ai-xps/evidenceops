C17 = {
    "case_id": "SYN-042",
    "claim_id": "C-17",
    "question": "Review the evidence in synthetic case SYN-042 and determine whether claim C-17 is adequately supported.",
    "claim_text": "Chest pain is a descendant of acute coronary syndrome.",
}


def test_unauthenticated_is_401(client) -> None:
    response = client.post("/api/v1/tasks", json=C17)
    assert response.status_code == 401


def test_c17_contradicted(client, analyst_headers) -> None:
    response = client.post("/api/v1/tasks", json=C17, headers=analyst_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["result"]["outcome"] == "contradicted"
    assert body["result"]["citations"]
    assert body["result"]["execution_plan"]["route"] == "standard"
    assert body["result"]["safety"]["clinical_use"] is False


def test_cross_tenant_is_404(client, analyst_headers, other_headers) -> None:
    created = client.post("/api/v1/tasks", json=C17, headers=analyst_headers)
    task_id = created.json()["task_id"]
    response = client.get(f"/api/v1/tasks/{task_id}", headers=other_headers)
    assert response.status_code == 404
    assert response.json() == {"detail": "task not found"}


def test_simple_lookup(client) -> None:
    headers = {"Authorization": "Bearer local-analyst-token", "Idempotency-Key": "simple-1"}
    response = client.post(
        "/api/v1/tasks",
        json={
            "case_id": "SYN-042",
            "question": "What does the Northmere fictional ACS note say about chest pain?",
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["result"]["execution_plan"]["route"] == "simple"
    assert response.json()["result"]["outcome"] in {"supported", "abstained"}


def test_idempotency_replay(client, analyst_headers) -> None:
    first = client.post("/api/v1/tasks", json=C17, headers=analyst_headers)
    second = client.post("/api/v1/tasks", json=C17, headers=analyst_headers)
    assert first.json()["task_id"] == second.json()["task_id"]


def test_review_interrupt_and_resume(client) -> None:
    headers = {"Authorization": "Bearer local-analyst-token", "Idempotency-Key": "review-1"}
    created = client.post(
        "/api/v1/tasks",
        json={
            "case_id": "SYN-042-REVIEW",
            "claim_id": "C-17",
            "question": "Review claim C-17 with a seeded verifier defect.",
            "claim_text": "Chest pain is a descendant of acute coronary syndrome.",
        },
        headers=headers,
    )
    assert created.status_code == 200, created.text
    assert created.json()["status"] == "awaiting_review"
    listing = client.get("/api/v1/reviews", headers={"Authorization": "Bearer local-reviewer-token"})
    assert listing.status_code == 200
    assert listing.json()["reviews"]
    review_id = listing.json()["reviews"][0]["review_id"]
    decided = client.post(
        f"/api/v1/reviews/{review_id}/decision",
        json={"decision": "approve", "rationale": "Synthetic reviewer accepts the contradicted finding."},
        headers={"Authorization": "Bearer local-reviewer-token"},
    )
    assert decided.status_code == 200, decided.text
