# Limitations

- Synthetic teaching cases only. Not clinically validated.
- Default runs use mock HIP and CTKG adapters.
- The claim assessor is `reference_synthetic`, not the claim-support lab.
- A same-process verifier is a critique pass, not independent clinical validation.
- Model-backed Hermes is blocked.
- AWS CLI was absent during implementation. Terraform is prepare-only.
- HIP has no retrieve-only HTTP route. Live mode maps `/ask` citations and ignores the answer.
- CTKG `/normalise` returns no candidates.
- Offline A/B/C/D numbers are mock measurements, not model-quality claims.
