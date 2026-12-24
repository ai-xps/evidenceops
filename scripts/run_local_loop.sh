#!/usr/bin/env bash
# Local production-style operator loop. Synthetic teaching only.
# Not clinically validated. Not for patient care.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

API_PORT="${EVIDENCEOPS_API_PORT:-8081}"
API_BASE="http://127.0.0.1:${API_PORT}"
HIP_BASE="${HIP_BASE_URL:-http://127.0.0.1:8000}"
CTKG_BASE="${CTKG_BASE_URL:-http://127.0.0.1:8001}"
SNOWSTORM_BASE="${SNOWSTORM_BASE_URL:-http://127.0.0.1:8088}"
ANALYST_TOKEN="${EVIDENCEOPS_LOCAL_ANALYST_TOKEN:-local-analyst-token}"
REVIEWER_TOKEN="${EVIDENCEOPS_LOCAL_REVIEWER_TOKEN:-local-reviewer-token}"
EVIDENCE_DIR="${ROOT}/var/operator-loop"
PID_FILE="${EVIDENCE_DIR}/api.pid"
LOG_FILE="${EVIDENCE_DIR}/api.log"
MAP_PATH="${EVIDENCEOPS_SNOMED_MAP_PATH:-${HOME}/Documents/TRUD/snomed-uk-clinical-43.2.0/maps/acs-map.json}"
RELEASE_PATH="${EVIDENCEOPS_SNOMED_RELEASE_PATH:-${HOME}/Documents/TRUD/snomed-uk-clinical-43.2.0/maps/release_id.txt}"

mkdir -p "${EVIDENCE_DIR}"

need() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "missing command: $1" >&2
    exit 1
  }
}

need curl
need python3
need docker
need uv

echo "Checking sibling services"
curl -fsS "${HIP_BASE}/health" >/dev/null
curl -fsS "${CTKG_BASE}/health" >/dev/null

SNOWSTORM_AVAILABLE=0
if curl -fsS "${SNOWSTORM_BASE}/actuator/health" >/dev/null 2>&1 || curl -fsS "${SNOWSTORM_BASE}/fhir" >/dev/null 2>&1; then
  SNOWSTORM_AVAILABLE=1
fi

echo "Starting Compose Postgres"
docker compose up -d postgres
for _ in $(seq 1 30); do
  if docker compose exec -T postgres pg_isready -U evidenceops -d evidenceops >/dev/null 2>&1; then
    break
  fi
  sleep 1
done
docker compose exec -T postgres pg_isready -U evidenceops -d evidenceops >/dev/null

uv run alembic upgrade head

stop_api() {
  if [[ -f "${PID_FILE}" ]]; then
    local pid
    pid="$(cat "${PID_FILE}")"
    if kill -0 "${pid}" >/dev/null 2>&1; then
      kill "${pid}" >/dev/null 2>&1 || true
      wait "${pid}" >/dev/null 2>&1 || true
    fi
    rm -f "${PID_FILE}"
  fi
}

free_operator_port() {
  if curl -fsS "${API_BASE}/health/live" >/dev/null 2>&1; then
    local pids
    pids="$(lsof -nP -t -iTCP:"${API_PORT}" -sTCP:LISTEN || true)"
    if [[ -n "${pids}" ]]; then
      echo "Stopping existing EvidenceOps listener on ${API_PORT}"
      # shellcheck disable=SC2086
      kill ${pids} >/dev/null 2>&1 || true
      sleep 1
    fi
  fi
}

start_api() {
  stop_api
  free_operator_port
  EVIDENCEOPS_INTEGRATION_MODE=live \
  EVIDENCEOPS_CHECKPOINTER=postgres \
  EVIDENCEOPS_WORKER_MODE=offline_mock \
  EVIDENCEOPS_VARIANT=C \
  EVIDENCEOPS_TERMINOLOGY_MODE="${EVIDENCEOPS_TERMINOLOGY_MODE:-ctkg}" \
  EVIDENCEOPS_SNOMED_MAP_PATH="${MAP_PATH}" \
  EVIDENCEOPS_SNOMED_RELEASE_PATH="${RELEASE_PATH}" \
  HIP_BASE_URL="${HIP_BASE}" \
  CTKG_BASE_URL="${CTKG_BASE}" \
  SNOWSTORM_BASE_URL="${SNOWSTORM_BASE}" \
  uv run uvicorn evidenceops.api.app:create_app --factory --host 127.0.0.1 --port "${API_PORT}" \
    >"${LOG_FILE}" 2>&1 &
  echo $! >"${PID_FILE}"
  for _ in $(seq 1 40); do
    if curl -fsS "${API_BASE}/health/live" >/dev/null 2>&1; then
      return 0
    fi
    sleep 0.5
  done
  echo "EvidenceOps API did not become live on ${API_BASE}" >&2
  tail -n 40 "${LOG_FILE}" >&2 || true
  exit 1
}

trap stop_api EXIT

export EVIDENCEOPS_TERMINOLOGY_MODE=ctkg
start_api

python3 - "${API_BASE}" "${ANALYST_TOKEN}" "${REVIEWER_TOKEN}" "${EVIDENCE_DIR}" <<'PY'
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

api, analyst, reviewer, evidence_dir = sys.argv[1:5]
out = Path(evidence_dir)


def request(method: str, path: str, token: str | None = None, body: dict | None = None, idem: str | None = None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if idem:
        headers["Idempotency-Key"] = idem
    req = urllib.request.Request(api + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
            return response.status, payload
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = {"detail": raw}
        return exc.code, payload


status, unauth = request("POST", "/api/v1/tasks", body={"case_id": "SYN-042", "question": "x"})
if status != 401:
    raise SystemExit(f"expected 401 without token, got {status} {unauth}")

status, ready = request("GET", "/health/ready")
if status != 200 or ready.get("terminology_mode") != "ctkg":
    raise SystemExit(f"ready check failed: {status} {ready}")
status, metrics = request("GET", "/metrics")
if status != 200 or metrics.get("redacted") is not True:
    raise SystemExit(f"metrics check failed: {status} {metrics}")
if any(token in json.dumps(metrics) for token in (analyst, reviewer)):
    raise SystemExit("metrics leaked a local token")

c17 = {
    "case_id": "SYN-042",
    "claim_id": "C-17",
    "question": "Review the evidence in synthetic case SYN-042 and determine whether claim C-17 is adequately supported.",
    "claim_text": "Chest pain is a descendant of acute coronary syndrome.",
}
status, created = request("POST", "/api/v1/tasks", analyst, c17, idem=f"loop-c17-{int(time.time())}")
if status != 200:
    raise SystemExit(f"C-17 failed: {status} {created}")
result = created["result"]
if result.get("outcome") != "contradicted":
    raise SystemExit(f"C-17 outcome {result.get('outcome')}")
citations = result.get("citations") or []
if not citations:
    raise SystemExit("C-17 returned no HIP citations")
if citations[0].get("source_id") != "northmere-acs-chest-pain":
    raise SystemExit(f"unexpected citation {citations[0].get('source_id')}")
terminology = result.get("terminology") or {}
coding = terminology.get("coding") or {}
if coding.get("code") != "CTKG-ACS-0010":
    raise SystemExit(f"default terminology code {coding.get('code')}")
if terminology.get("candidates") != []:
    raise SystemExit("candidates were invented")
task_id = created["task_id"]
status, trace = request("GET", f"/api/v1/tasks/{task_id}/trace", analyst)
if status != 200:
    raise SystemExit(f"trace failed: {status}")
evidence_steps = [step for step in trace.get("steps") or [] if step.get("node") == "evidence_researcher"]
if not evidence_steps or evidence_steps[0].get("detail", {}).get("query") != c17["claim_text"]:
    raise SystemExit("claim review did not retrieve with claim_text")

c19 = {
    "case_id": "SYN-042",
    "claim_id": "C-19",
    "question": "Review whether the synthetic troponin threshold claim is supported.",
    "claim_text": "A fictional troponin threshold of 99 decides this teaching case.",
}
status, abstained = request("POST", "/api/v1/tasks", analyst, c19, idem=f"loop-c19-{int(time.time())}")
if status != 200:
    raise SystemExit(f"C-19 failed: {status} {abstained}")
c19_outcome = (abstained.get("result") or {}).get("outcome")
if c19_outcome not in {"insufficient_evidence", "abstained"}:
    raise SystemExit(f"C-19 expected abstention, got {c19_outcome}")

review_req = {
    "case_id": "SYN-042-REVIEW",
    "claim_id": "C-17",
    "question": "Review claim C-17 with a seeded verifier defect.",
    "claim_text": "Chest pain is a descendant of acute coronary syndrome.",
}
status, paused = request("POST", "/api/v1/tasks", analyst, review_req, idem=f"loop-review-{int(time.time())}")
if status != 200:
    raise SystemExit(f"review task failed: {status} {paused}")
if paused.get("status") != "awaiting_review":
    raise SystemExit(f"expected awaiting_review, got {paused.get('status')}")
review_task_id = paused["task_id"]

out.joinpath("c17.json").write_text(json.dumps(created, indent=2), encoding="utf-8")
out.joinpath("c19.json").write_text(json.dumps({"outcome": c19_outcome, "task_id": abstained.get("task_id")}, indent=2), encoding="utf-8")
out.joinpath("review-pause.json").write_text(json.dumps(paused, indent=2), encoding="utf-8")
print(json.dumps({
    "c17_task_id": task_id,
    "c17_outcome": result.get("outcome"),
    "citation": citations[0].get("source_id"),
    "terminology_code": coding.get("code"),
    "c19_outcome": c19_outcome,
    "review_task_id": review_task_id,
    "review_status": paused.get("status"),
}))
PY

echo "Restarting API to prove Postgres checkpoint resume"
start_api

python3 - "${API_BASE}" "${ANALYST_TOKEN}" "${REVIEWER_TOKEN}" "${EVIDENCE_DIR}" <<'PY'
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

api, analyst, reviewer, evidence_dir = sys.argv[1:5]
out = Path(evidence_dir)
paused = json.loads(out.joinpath("review-pause.json").read_text(encoding="utf-8"))
review_task_id = paused["task_id"]


def request(method: str, path: str, token: str | None = None, body: dict | None = None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(api + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
            return response.status, payload
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = {"detail": raw}
        return exc.code, payload

status, task = request("GET", f"/api/v1/tasks/{review_task_id}", analyst)
if status != 200 or task.get("status") != "awaiting_review":
    raise SystemExit(f"review did not survive restart: {status} {task}")
status, reviews = request("GET", "/api/v1/reviews", reviewer)
if status != 200:
    raise SystemExit(f"list reviews failed: {status} {reviews}")
match = [row for row in reviews.get("reviews") or [] if row.get("task_id") == review_task_id]
if not match:
    raise SystemExit("pending review missing after restart")
review_id = match[0]["review_id"]
status, decided = request(
    "POST",
    f"/api/v1/reviews/{review_id}/decision",
    reviewer,
    {"decision": "approve", "rationale": "Operator loop resume after process restart."},
)
if status != 200:
    raise SystemExit(f"review decision failed: {status} {decided}")
status, resumed = request("GET", f"/api/v1/tasks/{review_task_id}", analyst)
if status != 200:
    raise SystemExit(f"resumed task fetch failed: {status}")
if resumed.get("status") != "completed":
    raise SystemExit(f"expected completed after approve, got {resumed.get('status')}")
outcome = (resumed.get("result") or {}).get("outcome")
if outcome != "contradicted":
    raise SystemExit(f"expected contradicted after resume, got {outcome}")
status, trace = request("GET", f"/api/v1/tasks/{review_task_id}/trace", analyst)
if status != 200:
    raise SystemExit("trace missing after resume")
report = {
    "review_task_id": review_task_id,
    "review_id": review_id,
    "status_after_restart": "awaiting_review",
    "status_after_approve": resumed.get("status"),
    "outcome_after_approve": outcome,
    "trace_steps": len(trace.get("steps") or []),
}
out.joinpath("review-resume.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report))
PY

echo "Running restore drill"
uv run python scripts/restore_drill.py
cp var/restore-drill.json "${EVIDENCE_DIR}/restore-drill.json"

if [[ "${SNOWSTORM_AVAILABLE}" -eq 1 && -f "${MAP_PATH}" && -f "${RELEASE_PATH}" ]]; then
  echo "Running opt-in snomed_uk terminology pass"
  export EVIDENCEOPS_TERMINOLOGY_MODE=snomed_uk
  start_api
  uv run python - "${API_BASE}" "${ANALYST_TOKEN}" "${EVIDENCE_DIR}" "${MAP_PATH}" "${RELEASE_PATH}" "${SNOWSTORM_BASE}" <<'PY'
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from evidenceops.config import Settings
from evidenceops.integrations.snowstorm import HttpSnowstormAdapter

api, analyst, evidence_dir, map_path, release_path, snowstorm_base = sys.argv[1:7]
out = Path(evidence_dir)


def request(method: str, path: str, token: str | None = None, body: dict | None = None, idem: str | None = None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if idem:
        headers["Idempotency-Key"] = idem
    req = urllib.request.Request(api + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
            return response.status, payload
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = {"detail": raw}
        return exc.code, payload


def redact(resolution: dict) -> dict:
    coding = resolution.get("coding") or {}
    return {
        "outcome": resolution.get("outcome"),
        "abstain_reason": resolution.get("abstain_reason"),
        "release_id": resolution.get("release_id"),
        "candidates": resolution.get("candidates"),
        "coding_system": coding.get("system"),
        "coding_key": coding.get("key"),
        "adapter": (resolution.get("provenance") or {}).get("adapter"),
    }

status, ready = request("GET", "/health/ready")
if status != 200 or ready.get("terminology_mode") != "snomed_uk":
    raise SystemExit(f"snomed ready check failed: {status} {ready}")
if not (ready.get("snowstorm") or {}).get("available"):
    raise SystemExit(f"Snowstorm not ready: {ready}")

c17 = {
    "case_id": "SYN-042",
    "claim_id": "C-17",
    "question": "Review the evidence in synthetic case SYN-042 and determine whether claim C-17 is adequately supported.",
    "claim_text": "Chest pain is a descendant of acute coronary syndrome.",
}
status, created = request("POST", "/api/v1/tasks", analyst, c17, idem=f"loop-snomed-c17-{int(time.time())}")
if status != 200:
    raise SystemExit(f"snomed C-17 failed: {status} {created}")
terminology = (created.get("result") or {}).get("terminology") or {}
if terminology.get("candidates") != []:
    raise SystemExit("snomed candidates were invented")
if terminology.get("outcome") not in {"matched", "abstained"}:
    raise SystemExit(f"unexpected snomed outcome {terminology.get('outcome')}")
if terminology.get("outcome") == "matched":
    coding = terminology.get("coding") or {}
    if coding.get("system") != "http://snomed.info/sct":
        raise SystemExit(f"unexpected snomed system {coding.get('system')}")
    if terminology.get("release_id") != "SNOMEDCT-UK/20261118":
        raise SystemExit(f"unexpected snomed release {terminology.get('release_id')}")

settings = Settings(
    evidenceops_terminology_mode="snomed_uk",
    snowstorm_base_url=snowstorm_base,
    evidenceops_snomed_map_path=map_path,
    evidenceops_snomed_release_path=release_path,
)
adapter = HttpSnowstormAdapter(settings)
unknown = adapter.resolve("not a teaching surface").model_dump()
unmatched = adapter.resolve("radiation to arm").model_dump()
if unknown.get("outcome") != "abstained" or unknown.get("candidates") != []:
    raise SystemExit(f"unknown span did not abstain: {unknown}")
if unmatched.get("outcome") != "abstained" or unmatched.get("candidates") != []:
    raise SystemExit(f"unmatched key did not abstain: {unmatched}")

note = {
    "terminology_mode": "snomed_uk",
    "ready": {
        "status": ready.get("status"),
        "snowstorm_available": (ready.get("snowstorm") or {}).get("available"),
    },
    "chest_pain": redact(terminology),
    "unknown_span": redact(unknown),
    "unmatched_key": {
        "teaching_key": "radiation-to-arm",
        **redact(unmatched),
    },
    "release_file": Path(release_path).read_text(encoding="utf-8").strip(),
}
blob = json.dumps(note)
if "TEST-LOOKUP" in blob:
    raise SystemExit("placeholder leaked unexpectedly")
out.joinpath("snomed-pass.json").write_text(json.dumps(note, indent=2), encoding="utf-8")
print(json.dumps(note, indent=2))
PY
else
  python3 - "${EVIDENCE_DIR}" <<'PY'
import json
import sys
from pathlib import Path
Path(sys.argv[1]).joinpath("snomed-pass.json").write_text(
    json.dumps({"skipped": True, "reason": "Snowstorm or local map unavailable"}, indent=2),
    encoding="utf-8",
)
print("snomed_uk pass skipped: Snowstorm or local map unavailable")
PY
fi

echo "Restoring default CTKG terminology and reconfirming CTKG-ACS-0010"
export EVIDENCEOPS_TERMINOLOGY_MODE=ctkg
start_api
python3 - "${API_BASE}" "${ANALYST_TOKEN}" "${EVIDENCE_DIR}" <<'PY'
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

api, analyst, evidence_dir = sys.argv[1:4]
out = Path(evidence_dir)


def request(method: str, path: str, token: str | None = None, body: dict | None = None, idem: str | None = None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if idem:
        headers["Idempotency-Key"] = idem
    req = urllib.request.Request(api + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
            return response.status, payload
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = {"detail": raw}
        return exc.code, payload

status, ready = request("GET", "/health/ready")
if status != 200 or ready.get("terminology_mode") != "ctkg":
    raise SystemExit(f"CTKG restore ready failed: {status} {ready}")
c17 = {
    "case_id": "SYN-042",
    "claim_id": "C-17",
    "question": "Review the evidence in synthetic case SYN-042 and determine whether claim C-17 is adequately supported.",
    "claim_text": "Chest pain is a descendant of acute coronary syndrome.",
}
status, created = request("POST", "/api/v1/tasks", analyst, c17, idem=f"loop-ctkg-reconfirm-{int(time.time())}")
if status != 200:
    raise SystemExit(f"CTKG reconfirm failed: {status} {created}")
coding = ((created.get("result") or {}).get("terminology") or {}).get("coding") or {}
if coding.get("code") != "CTKG-ACS-0010":
    raise SystemExit(f"default CTKG not restored: {coding.get('code')}")
out.joinpath("ctkg-reconfirm.json").write_text(
    json.dumps({"terminology_mode": "ctkg", "code": coding.get("code"), "system": coding.get("system")}, indent=2),
    encoding="utf-8",
)
print(json.dumps({"ctkg_reconfirm": coding.get("code")}))
PY

python3 - "${API_BASE}" "${EVIDENCE_DIR}" <<'PY'
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

api, evidence_dir = sys.argv[1:3]
root = Path(evidence_dir)
c17 = json.loads(root.joinpath("c17.json").read_text(encoding="utf-8"))
c19 = json.loads(root.joinpath("c19.json").read_text(encoding="utf-8"))
resume = json.loads(root.joinpath("review-resume.json").read_text(encoding="utf-8"))
restore = json.loads(root.joinpath("restore-drill.json").read_text(encoding="utf-8"))
snomed = json.loads(root.joinpath("snomed-pass.json").read_text(encoding="utf-8"))
ctkg = json.loads(root.joinpath("ctkg-reconfirm.json").read_text(encoding="utf-8"))
result = c17["result"]
coding = (result.get("terminology") or {}).get("coding") or {}
note = {
    "date": datetime.now(UTC).isoformat(),
    "label": "production-style demonstrator",
    "clinical_use": False,
    "validation": "not_clinically_validated",
    "api": api,
    "checkpointer": "postgres",
    "integration_mode": "live",
    "terminology_mode": "ctkg",
    "hip_retrieval": "claim_text",
    "c17_outcome": result.get("outcome"),
    "citation": (result.get("citations") or [{}])[0].get("source_id"),
    "terminology_code": coding.get("code"),
    "release_id": (result.get("terminology") or {}).get("release_id"),
    "c19_outcome": c19.get("outcome"),
    "review_resume": resume,
    "restore": restore.get("postgres"),
    "snomed_uk": snomed,
    "ctkg_reconfirm": ctkg,
}
root.joinpath("loop-evidence.json").write_text(json.dumps(note, indent=2), encoding="utf-8")
walkthrough = [
    "# Operator walkthrough",
    "",
    "Teaching and portfolio evidence only. Not clinically validated. Not for patient care.",
    "",
    f"- API: `{api}`",
    "- Checkpointer: Postgres",
    "- Default terminology: CTKG `CTKG-ACS-0010`",
    f"- C-17 outcome: `{note['c17_outcome']}` with citation `{note['citation']}`",
    f"- Abstention: C-19 `{note['c19_outcome']}`",
    "- Review pause survived API restart, then reviewer approve completed the task",
    f"- Restore drill: `{json.dumps(restore.get('postgres') or {})}`",
    f"- SNOMED opt-in pass: `{json.dumps(snomed.get('chest_pain') or snomed)}`",
    f"- CTKG reconfirm after SNOMED: `{ctkg.get('code')}`",
    "",
    "HIP claim reviews retrieve with `claim_text`. The SYN-042 review question still abstains on live HIP.",
]
root.joinpath("WALKTHROUGH.md").write_text("\n".join(walkthrough) + "\n", encoding="utf-8")
print(json.dumps(note, indent=2))
PY

echo "Operator loop completed. Evidence in ${EVIDENCE_DIR}"
