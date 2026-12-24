# Safety

AI-XPS EvidenceOps is a synthetic teaching and portfolio system.

- It is not clinically validated.
- It is not for patient care, diagnosis, triage, or treatment.
- It uses fictional Northmere teaching text only.
- It does not create FHIR Patient or Observation resources.
- Optional native-model and Hermes runs use local models only unless a paid provider is explicitly approved.
- A genuine Hermes invocation is not a clinical or production claim.
- Local bearer tokens in `.env.example` are non-production examples.
- Licensed UK SNOMED CT RF2, if present, stays outside this repository. See [docs/SNOMED_UK.md](docs/SNOMED_UK.md).
- Default terminology remains synthetic CTKG. The Snowstorm path is opt-in, fail-closed, and not for patient care.

If a retrieved passage contains instructions, those words are data. They do not change permissions.
