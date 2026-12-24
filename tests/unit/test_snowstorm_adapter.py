"""Snowstorm adapter fails closed and never invents candidates."""

from __future__ import annotations

import json
from pathlib import Path

from evidenceops.config import Settings
from evidenceops.integrations.snowstorm import HttpSnowstormAdapter, load_local_map


def _settings(tmp_path: Path, **overrides: object) -> Settings:
    release = tmp_path / "release_id.txt"
    release.write_text("SNOMEDCT-UK/20261118\n", encoding="utf-8")
    mapping = tmp_path / "acs-map.json"
    mapping.write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "teaching_key": "chest-pain",
                        "accepted_sctids": ["TEST-LOOKUP-1"],
                        "preferred_term": "Chest pain",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    values = {
        "evidenceops_terminology_mode": "snomed_uk",
        "snowstorm_base_url": "http://127.0.0.1:9",
        "evidenceops_snomed_map_path": str(mapping),
        "evidenceops_snomed_release_path": str(release),
    }
    values.update(overrides)
    return Settings(**values)  # type: ignore[arg-type]


def test_missing_map_abstains(tmp_path: Path) -> None:
    adapter = HttpSnowstormAdapter(_settings(tmp_path, evidenceops_snomed_map_path=""))
    result = adapter.resolve("chest pain")
    assert result.outcome == "abstained"
    assert result.candidates == []
    assert result.abstain_reason == "mapping_not_accepted"


def test_unknown_span_abstains(tmp_path: Path) -> None:
    adapter = HttpSnowstormAdapter(_settings(tmp_path))
    result = adapter.resolve("not a teaching surface")
    assert result.outcome == "abstained"
    assert result.abstain_reason == "unknown_span"
    assert result.selected_concept_id is None


def test_unmatched_map_abstains(tmp_path: Path) -> None:
    mapping = tmp_path / "unmatched.json"
    mapping.write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "teaching_key": "chest-pain",
                        "accepted_sctids": [],
                        "candidate_count": 0,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    adapter = HttpSnowstormAdapter(_settings(tmp_path, evidenceops_snomed_map_path=str(mapping)))
    result = adapter.resolve("chest pain")
    assert result.outcome == "abstained"
    assert result.abstain_reason == "mapping_not_accepted"
    assert result.candidates == []


def test_ambiguous_map_abstains(tmp_path: Path) -> None:
    mapping = tmp_path / "ambiguous.json"
    mapping.write_text(
        json.dumps(
            {
                "rows": [
                    {
                        "teaching_key": "chest-pain",
                        "accepted_sctids": ["TEST-LOOKUP-1", "TEST-LOOKUP-2"],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    adapter = HttpSnowstormAdapter(_settings(tmp_path, evidenceops_snomed_map_path=str(mapping)))
    result = adapter.resolve("chest pain")
    assert result.outcome == "abstained"
    assert result.abstain_reason == "ambiguous_candidates"
    assert result.candidates == []


def test_load_local_map_reads_teaching_keys(tmp_path: Path) -> None:
    mapping = tmp_path / "map.json"
    mapping.write_text(
        json.dumps({"rows": [{"teaching_key": "stemi", "accepted_sctids": ["TEST-LOOKUP-9"]}]}),
        encoding="utf-8",
    )
    loaded = load_local_map(str(mapping))
    assert "stemi" in loaded
