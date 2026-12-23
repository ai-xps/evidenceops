# Project aim and objectives

Public repository: `https://github.com/ai-xps/evidenceops`

## Aim

Demonstrate, with inspectable evidence, that a bounded multi-agent evidence review can be orchestrated safely on synthetic healthcare teaching cases.

EvidenceOps keeps retrieval, terminology, claim assessment, verification, and human review as separate responsibilities. One LangGraph controller retains control. Specialists cannot grant themselves tools, skip policy, or treat a generated HIP answer as claim truth.

## Objectives

1. Freeze typed contracts, a task state machine, and deny-by-default tool policy before any specialist runs.
2. Retrieve fictional evidence through HIP citations only, and resolve terminology through CTKG without inventing candidates.
3. Assess synthetic claims with a labelled reference assessor grounded only in stored evidence IDs.
4. Challenge drafts with an independent verifier, revise at most twice, then interrupt for human review when needed.
5. Persist tasks, traces, policy decisions, and review records with tenant isolation.
6. Compare orchestration variants A/B/C/D on a development split, then report a frozen held-out split separately.
7. Publish limitations honestly: mock-by-default, separate model and Hermes scoreboards, AWS prepare-only, not clinically validated.

## Success criteria

- SYN-042 / C-17 returns `contradicted` with citations and an execution plan in mock mode.
- Invalid or forbidden tool calls never execute.
- Cross-tenant task reads return the same 404 body as a missing task.
- Held-out results are reported separately from the 40 development scenarios.
- README commands work from a clean checkout.

## Non-goals

- Clinical decision support
- Live patient data
- Editing HIP, CTKG, claim-support lab, Hermes, or the reliability benchmark repositories
- Terraform apply, cloud deploy, or paid model calls
- Claiming that a same-model verifier is independent validation
