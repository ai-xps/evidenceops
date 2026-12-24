# FAQ

**Is this a medical device?**  
No.

**Why ignore the HIP answer?**  
HIP `/ask` generates text. EvidenceOps prefers `/retrieve`, which does not call the writer. If `/ask` is used as a fallback, only citations are treated as evidence.

**Why did live HIP return no citations for the SYN-042 review question?**  
HIP `/ask` abstains with `weak_support` on that meta-review wording. Claim reviews therefore send `claim_text` as the retrieval query. Live `/retrieve` returns fused passages for the review wording; those passages are not a claim assessment. Mock fixtures do not depend on query wording.

**Why does CTKG return no candidates?**  
The live `/normalise` contract does not include them. Inventing candidates would fake certainty.

**Why is UK SNOMED CT not the default?**  
The public teaching loop stays licence-clean on synthetic CTKG. Licensed RF2 is loaded only into local Snowstorm, and EvidenceOps uses it only when `EVIDENCEOPS_TERMINOLOGY_MODE=snomed_uk`. That opt-in path is featured in the operator loop and fails closed.

**Why is Nous Hermes not the recorded genuine run?**  
Nous Portal is not logged in. The isolated worker used local Ollama `gpt-oss:20b` instead. Install status alone is never a Hermes pass.

**Why 404 for another tenant's task?**  
A 403 would confirm that the task exists.

**Can I apply Terraform from this repo?**  
Not in this implementation. The `eu-west-2` sketch validates only. See [AWS_STAGING.md](AWS_STAGING.md).
