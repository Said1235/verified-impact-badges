# Requirements — Proof-of-Impact Badges (contract only)

> **2.0.0:** proof of control and evidence ownership changed; `PROOF_OF_CONTROL.md` supersedes any statement here about `control_url`, page-text markers or signatures.

Scope: one GenLayer Intelligent Contract (`contracts/proof_of_impact_badges.py`, GenVM v0.4), its tests, scripts and docs.
Out of scope (deliberately not built): any frontend, wallet UI, ERC-721/ERC-5192 layer, administrator powers, upgrade mechanism, revocation.

## Functional requirements (all implemented and tested)
| ID | Requirement |
|----|-------------|
| FR1 | Zero-argument constructor; catalog, criteria version and limits are constants of the source (nothing is supplied at deploy time). |
| FR2 | Five fixed badges (`LIVE_BUILDER`, `OPEN_SOURCE_CONTRIBUTOR`, `TECHNICAL_AUTHOR`, `SECURITY_RESEARCHER`, `COMMUNITY_CREATOR`), each with a closed rubric of criterion IDs, versioned by `CRITERIA_VERSION = "1"`. Every claim stores the criteria version it was evaluated under. |
| FR3 | `submit_claim` allocates a monotonic claim id inside the transaction and returns it. No lookup ever uses wallet-list diffs or "latest record". |
| FR4 | Idempotency: key = Keccak256(claimant, badge, criteria version, canonical primary URL, nonce). A repeat returns the same id and writes nothing. |
| FR5 | Uniqueness: one live claim per (claimant, badge, criteria version, canonical primary URL); a REJECTED claim blocks the same evidence. Other wallets may claim the same evidence (shared work) but must prove their own control. |
| FR6 | Proof of control: a marker `poi1-<32 hex>` derived from contract address, chain id, claim id, claimant, criteria version and badge. The claimant publishes it on the primary page or on a separate control URL; the contract checks it deterministically. |
| FR7 | Evaluation (`evaluate_claim`, claimant only): fetch evidence, check marker, count independent sources, ask the LLM for per-criterion results from a closed vocabulary, derive the decision in contract code. |
| FR8 | Application challenge window of 7 days; one open challenge at a time, one per challenger per evidence version, never by the claimant, no global cap; at least 48 h remain after a failed challenge; an unreachable source stops blocking after 7 days. |
| FR9 | `resolve_challenge` (anyone) re-fetches the ORIGINAL claim evidence and the challenge evidence and reaches a consensus-bound outcome. |
| FR10 | `finalize_claim` (anyone) only after the deadline and with no open challenge; issues exactly one credential. |
| FR11 | Soulbound credential record: no transfer, approval, reassignment or revocation method exists. |
| FR12 | Bounded views: claim by id, challenge, evidence version, credential, catalog, limits, paginated claims per claimant (page ≤ 50). |

## Non-functional requirements
Determinism outside the non-deterministic block; no storage access inside it; every input bounded (URL ≤ 512 chars, handle ≤ 64, nonce ≤ 32, ≤ 2 extra URLs, body ≤ 400 000 bytes, LLM reply ≤ 1 500 chars, prompt text ≤ 6 000 chars per source); all limits live in one constants section; errors classified `[EXPECTED]`, `[TRANSIENT]`, `[LLM_ERROR]`.

## What the contract can and cannot prove
It can show that, at the time observed, the claimant controls a public location (marker), that public pages exist with the observed content (commitment), and what an LLM judged against a closed rubric. It does NOT prove legal identity, that a wallet belongs to a human, exclusive ownership, genuine users or follower authenticity, or absence of plagiarism elsewhere. Evidence is classified as observed (fetched, committed), inferred (LLM criterion results), unverified (anything not fetched) or unavailable (`HTTP_4XX`, `TOO_SHORT`, …); inference is never promoted to fact.

## Assumptions / unresolved questions
1. Studionet is the target (chain 61999). Not deployed from this environment.
2. Thresholds are heuristics, not measurements: `MIN_TEXT_CHARS = 200`, `NEAR_DUP_PERCENT = 80`, `REVIEW_WINDOW_SECONDS = 604800`, `COMMUNITY_CREATOR` needs 2 independent sources ("recurring" cannot be shown by one page). They are constants and boundary-tested; their suitability needs real-world calibration.
3. Fee behaviour was not profiled (no network access to Studionet here).
