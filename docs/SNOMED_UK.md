# Licensed UK SNOMED CT path

Teaching and portfolio use only. Not clinically validated. Not for patient care.

This page records the vision, RF2 load plan, and safety contract for the opt-in UK SNOMED CT path. It does not vendor RF2, SCTIDs, or SNOMED description text into this repository.

## Vision

Keep four jobs separate.

| System | Job |
| --- | --- |
| HIP | Citation retrieval from the synthetic corpus |
| CTKG | Default synthetic ACS terminology (`CTKG-ACS-*`) |
| Local Snowstorm | Licensed UK SNOMED CT lookup from TRUD item 101 RF2 |
| EvidenceOps | Review loop that can call CTKG by default, or Snowstorm only when `EVIDENCEOPS_TERMINOLOGY_MODE=snomed_uk` |

RF2 is the official SNOMED CT release format. Snapshot files are loaded into local Snowstorm. Full and Delta stay on disk for audit. The public teaching loop stays licence-clean because the RF2 zip, unpacked release, Elasticsearch index, and ACS map live outside GitHub, HIP, CTKG `data/`, and the default Docker image.

Default runtime remains mock plus synthetic CTKG. `snomed_uk` is opt-in and fail-closed. If Snowstorm, the release id, or the local map is missing, EvidenceOps abstains. It does not fall back to CTKG while `snomed_uk` is selected.

## Why this shape

- TRUD item 101 is the UK Clinical Edition the operator already named: RF2 Full, Snapshot and Delta, release `SNOMEDCT2_43.2.0_20261118000001`.
- Item 101 is an extension-style pack, not the Monolith. Snowstorm therefore loads International Snapshot onto `MAIN`, then the UK modules onto `MAIN/SNOMEDCT-UK`.
- Snapshot is the Snowstorm-recommended development load. Full history is unnecessary for ACS lookup. Generated Delta files are not used.
- UK module dependency order is International, then UK Edition, then UK Clinical, then UK Clinical Refsets. Loading Clinical before Edition would leave the semantic index incomplete.
- A local ACS map binds synthetic teaching keys to one accepted SCTID after Snowstorm lookup. Preferred-term or accepted synonym only. Two plausible SCTIDs abstain.
- HIP does not call Snowstorm and does not store SCTIDs. CTKG public import still rejects SNOMED URIs.

## RF2 packages used

Local storage: `~/Documents/TRUD/snomed-uk-clinical-43.2.0/`

| Package | Role in Snowstorm |
| --- | --- |
| `SnomedCT_InternationalRF2_PRODUCTION_20260801T120000Z` Snapshot | Edition load onto `MAIN` |
| `SnomedCT_UKEditionRF2_PRODUCTION_20261118T000001Z` Snapshot | First UK module on `MAIN/SNOMEDCT-UK` |
| `SnomedCT_UKClinicalRF2_PRODUCTION_20261118T000001Z` Snapshot | UK Clinical extension |
| `SnomedCT_UKClinicalRefsetsRF2_PRODUCTION_20261118T000001Z` Snapshot | UK Clinical refsets |

The combined original TRUD zip is kept for provenance. Snowstorm is not given that multi-folder zip.

## Safety contract

- Licensed RF2 stays on this machine under the TRUD affiliate licence.
- Do not commit RF2, SCTID lists, SNOMED preferred terms from the licensed release, TRUD credentials, or the local ACS map.
- Do not load SNOMED into HIP or public CTKG `data/`.
- Do not use NHS `production2`.
- Snowstorm and Elasticsearch bind to localhost for this teaching loop.
- `snomed_uk` never invents candidates. Abstention reasons stay the existing set.
- Chest pain must not resolve as a descendant of acute coronary syndrome.
- Passing a local lookup is not clinical validation and not permission to use SNOMED CT in care.
- Change the TRUD password if it has appeared in chat or logs.

## Operator sequence

1. Keep the synthetic CTKG loop healthy.
2. Start local Elasticsearch and Snowstorm on `127.0.0.1:8088`.
3. Import International Snapshot to `MAIN` and wait for `COMPLETED`.
4. Create code system `SNOMEDCT-UK` with `dependantVersionEffectiveTime` `20260801`.
5. Import UK Edition, UK Clinical, then UK Clinical Refsets Snapshots onto `MAIN/SNOMEDCT-UK`.
6. Confirm FHIR `$lookup` with the UK version URI returned by local Snowstorm `GET /fhir/CodeSystem`. Snowstorm rejects a branch path in the FHIR `version` parameter.
7. Build `~/Documents/TRUD/snomed-uk-clinical-43.2.0/maps/acs-map.json` from those lookups.
8. Write the release id file `SNOMEDCT-UK/20261118`.
9. Run one EvidenceOps terminology call with `EVIDENCEOPS_TERMINOLOGY_MODE=snomed_uk`.
10. Re-run the default CTKG path and confirm `CTKG-ACS-0010` is unchanged.

## Fail-closed cases

| Condition | Result |
| --- | --- |
| Missing release file | `provenance_missing` |
| Requested release differs from the local release file | `release_mismatch` |
| Missing local map | `mapping_not_accepted` |
| Unknown teaching surface | `unknown_span` |
| Zero or many accepted SCTIDs | `ambiguous_candidates` or `mapping_not_accepted` |
| Snowstorm down | adapter unavailable; no CTKG fallback |
| Inactive concept | `inactive_concept` |

## Recorded local load, 24 December 2026

- International Snapshot imported to `MAIN`, version `20260801`
- `SNOMEDCT-UK` created with dependant version `20260801`
- UK Edition Snapshot imported
- UK Clinical Snapshot content committed on `MAIN/SNOMEDCT-UK`. Snowstorm then refused to create a second `20261118` version because UK Edition had already created that version. The working branch still holds the Clinical content
- UK Clinical Refsets Snapshot imported with `createCodeSystemVersion=false`
- FHIR `$lookup` succeeds only with the UK edition version URI, not with the branch path
- Local ACS map accepted 19 of 23 teaching keys. Ambiguous or unmatched keys abstain
- Live `snomed_uk` adapter matched chest pain, ACS, STEMI, NSTEMI, and unstable angina, and abstained on an unknown surface
- Default CTKG `/normalise` still returned `CTKG-ACS-0010`
- On this loaded release, chest pain is not an ancestor-walk descendant of ACS. ACS descendant total is 1, so STEMI, NSTEMI, and unstable angina are also not under ACS on this release. The synthetic CTKG hierarchy is therefore not copied onto SNOMED CT

## Current boundary

This path is a local production-style demonstrator. It is not NHS production, not a clinical coding system, and not a replacement for the synthetic CTKG default.

## Host JVM path

Docker RAM on the authoring machine was insufficient for Elasticsearch plus Snowstorm. The loaded stack therefore runs on the host: Java 17, Elasticsearch 8.17, and Snowstorm 10.11.2 bound to `127.0.0.1:8088`. Default Docker images and Compose do not bundle RF2, Elasticsearch, or Snowstorm.

## Production-led featuring

The operator loop `bash scripts/run_local_loop.sh` records the default CTKG pass, then this opt-in SNOMED pass when Snowstorm is healthy, then reconfirms `CTKG-ACS-0010`. `/health/ready` reports Snowstorm availability in `snomed_uk` mode. Public evidence records teaching keys, outcomes, and the release id. It does not record SCTIDs.

AWS staging, if later approved, still defaults to synthetic CTKG. Licensed RF2 is not uploaded to S3, ECR, images, or Terraform state. See [AWS_STAGING.md](AWS_STAGING.md).
