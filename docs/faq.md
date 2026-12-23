# FAQ

**Is this a medical device?**  
No.

**Why ignore the HIP answer?**  
HIP `/ask` generates text. EvidenceOps treats only citations as evidence.

**Why does CTKG return no candidates?**  
The live `/normalise` contract does not include them. Inventing candidates would fake certainty.

**Why is Nous Hermes not the recorded genuine run?**  
Nous auth currently requires relogin. The isolated worker used local Ollama `gpt-oss:20b` instead. Install status alone is never a Hermes pass.

**Why 404 for another tenant's task?**  
A 403 would confirm that the task exists.

**Can I apply Terraform from this repo?**  
Not in this implementation. CI validates only.
