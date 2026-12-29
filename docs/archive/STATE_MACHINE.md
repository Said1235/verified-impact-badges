# State machine

> **2.0.0:** proof of control and evidence ownership changed; `PROOF_OF_CONTROL.md` supersedes any statement here about `control_url`, page-text markers or signatures.

States: `SUBMITTED, IN_REVIEW, CHALLENGED, NEEDS_MORE_EVIDENCE, APPROVED, REJECTED`. (`REVOKED` from the initial proposal is **not implemented**: a safe post-approval revocation procedure was not designed; no revocation surface exists.)

| From | Operation (caller) | Guard | To |
|---|---|---|---|
| — | `submit_claim` (any) | inputs valid, unique | SUBMITTED |
| SUBMITTED | `evaluate_claim` (claimant) | consensus decision SUPPORTED | IN_REVIEW (deadline = tx time + 604 800 s) |
| SUBMITTED | `evaluate_claim` | INCONCLUSIVE | NEEDS_MORE_EVIDENCE |
| SUBMITTED | `evaluate_claim` | NOT_SUPPORTED (a criterion CONTRADICTED) | REJECTED |
| SUBMITTED or NEEDS_MORE_EVIDENCE | `update_evidence` (claimant) | version < 5, no URL conflict | SUBMITTED (version + 1, previous version archived) |
| IN_REVIEW | `challenge_claim` (not claimant) | now < deadline, challenger new for this evidence version | CHALLENGED |
| CHALLENGED | `resolve_challenge` (any) | outcome NOT_SUBSTANTIATED | IN_REVIEW (deadline ≥ now + 48 h) |
| CHALLENGED | `resolve_challenge` | outcome SUBSTANTIATED | REJECTED |
| CHALLENGED | `resolve_challenge` | EVIDENCE_CHANGED (primary content/commit changed or vanished) | NEEDS_MORE_EVIDENCE (challenge marked SUPERSEDED) — *refinement of the proposal: the stale evaluation can never be finalised* |
| CHALLENGED | `resolve_challenge` | INDETERMINATE | transaction reverts; stays CHALLENGED |
| IN_REVIEW | `finalize_claim` (any) | now ≥ deadline | APPROVED + one credential |

Every other (state, operation) pair reverts (`BAD_STATE`, `CHALLENGE_PENDING`, `ALREADY_FINAL`); the full 6×5 matrix is a parametrised test. `REJECTED` and `APPROVED` are terminal.

Boundaries (tested with the transaction clock): challenge allowed at deadline − 1 s, rejected at deadline and after; finalisation rejected at deadline − 1 s, allowed at deadline. After a failed challenge the deadline is max(old, now + 48 h). From 7 days after a challenge was filed, an unreachable challenger URL counts as not substantiated and an unreachable primary asks for new evidence.

## Application period vs protocol finality
The application window is purely contract logic over the transaction time. Protocol appeals/finalisation are consensus-layer concepts with no in-contract query; the contract does not claim to know whether an accepted transaction is finalised. Consumers must treat an `APPROVED` read as application-final only once the underlying write transaction is finalised on GenLayer.
