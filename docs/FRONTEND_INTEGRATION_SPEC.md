# Frontend Integration Specification — Proof-of-Impact Badges (contract 3.0.0)
> Give this file and `contract_schema.json` to the frontend designer. **It replaces every earlier version** (signatures changed). Do not invent methods, fields or states. Source sha256 `70cd7939404d8e9392e38d81ca01c849b03d50244c62979b8de365e0075686a9`. Not deployed: keep the address configurable.

## Brief
Web frontend for a GenLayer Intelligent Contract issuing wallet-bound, non-transferable badges for **GitHub** work. No admin, transfer, revocation, payment to the contract (only network fees), upload or NFT.

## Network
Studionet, chain id 61999, RPC `https://studio.genlayer.com/api`, explorer `https://explorer-studio.genlayer.com`, `genlayer-js` 2.0.0. Every write needs estimated fees `fees: { distribution, feeValue }`.

## Writes
| Method | Returns | Who | State |
|---|---|---|---|
| `submit_claim(badge str, primary_url str, handle str, nonce str)` | claim id | anyone | — |
| `update_evidence(claim_id int, primary_url str)` | version | claimant | SUBMITTED, NEEDS_MORE_EVIDENCE |
| `evaluate_claim(claim_id int)` | state | claimant | SUBMITTED (slow) |
| `challenge_claim(claim_id int, reason str, evidence_url str)` | index | not the claimant | IN_REVIEW before deadline |
| `resolve_challenge(claim_id int)` | state | anyone | CHALLENGED (slow) |
| `finalize_claim(claim_id int)` | none | anyone | IN_REVIEW at/after deadline |
Return values may not reach the client: re-read state; recover ids with `get_claim_id_by_request(address, badge, primary_url, nonce)` (store the nonce before sending; identical resubmission returns the same claim).

## Views
`get_claim(id)` → `claim_id, claimant, badge, criteria_version, state, handle, marker, evidence_version, primary_url, proof_url, evidence_kind, primary_commit, result_decision, result_json, result_hash, submitted_at, review_deadline, challenge_count, open_challenge, finalized_at` · `get_marker(id)` · `get_claim_id_by_request(...)` · `list_claims_by_claimant(claimant, offset, limit≤50)` · `get_challenge(id, index)` → `claim_id, index, challenger, reason, evidence_url, evidence_version, state, created_at, resolved_at, result_json` · `get_evidence_version(id, v)` → `claim_id, version, primary_url, proof_url, primary_commit, result_decision, result_hash` · `get_credential(id)` → `claim_id, claimant, badge, criteria_version, evidence_commit, result_hash, issued_at, status` · `get_catalog()` → `badges{B:{criteria[], evidence_kinds[]}}, challenge_reasons[]` · `get_limits()`.

## Wizard
1. **GitHub username** (`handle`).
2. **Badge and URL:**
   - OPEN_SOURCE_CONTRIBUTOR: `https://github.com/<owner>/<repo>/pull/<n>` — merged, opened by you, repository not yours, ≤50 commits all yours.
   - LIVE_BUILDER: `https://github.com/<you>/<repo>` with GitHub Pages enabled.
   - TECHNICAL_AUTHOR, SECURITY_RESEARCHER, COMMUNITY_CREATOR: `https://github.com/<you>/<repo>`.
   Repositories: not a fork, public, most recent commits yours, meaningful README. No other websites are accepted.
3. **Submit**, then show `marker` with a copy button: "Add this code to your GitHub bio (Settings → Public profile → Bio), separated by spaces."
4. **Evaluate**. Afterwards the user may remove the code.
Challenge reasons: `FAKE_EVIDENCE, FALSE_ATTRIBUTION, MIRRORED_CONTENT, NOT_SUBSTANTIVE, PLAGIARISM` plus a public https URL.

## States
SUBMITTED (Evaluate, Edit) · IN_REVIEW (Challenge / Finalize after deadline) · CHALLENGED (Resolve) · NEEDS_MORE_EVIDENCE (Edit, max 5 versions) · APPROVED · REJECTED. `review_deadline` can move later after a failed challenge.

## `result_json`
`decision` SUPPORTED|NOT_SUPPORTED|INCONCLUSIVE · `control` PROVEN|NOT_FOUND · `criteria [[id, MET|NOT_MET|CONTRADICTED|INDETERMINATE]]` (empty = not evaluated) · `sources[{role: PRIMARY|CONTROL, status, chars, commit}]` · `reasons` CONTROL_NOT_PROVEN, SOURCE_UNUSABLE, CRITERION_*.
Messages for `status`: `NOT_OWNED` "GitHub does not attribute this to your account" · `NOT_AUTHORED` "the commits are not (mostly) yours" · `NOT_MERGED` · `NOT_PUBLISHED` "enable GitHub Pages" · `TOO_SHORT`/`HTTP_4XX` "README missing or too short".

## Errors
`[EXPECTED]`: BAD_BADGE, BAD_HANDLE, BAD_NONCE, BAD_URL, UNSUPPORTED_EVIDENCE, EVIDENCE_KIND_NOT_ALLOWED, HANDLE_MISMATCH, OWN_REPOSITORY, ACTIVE_CLAIM_EXISTS, REJECTED_EVIDENCE_REUSE, NOT_FOUND, NOT_CLAIMANT, BAD_STATE, TOO_MANY_VERSIONS, CHALLENGE_PENDING, WINDOW_CLOSED, SELF_CHALLENGE, BAD_REASON, CHALLENGE_EVIDENCE_IS_CLAIM_EVIDENCE, ALREADY_CHALLENGED, CHALLENGE_INDETERMINATE, WINDOW_OPEN, ALREADY_FINAL, BAD_ADDRESS, BAD_PAGE, BAD_TIME, RESULT_INVALID.
`[TRANSIENT]` (includes GitHub rate limit): nothing changed, retry later. `[LLM_ERROR]`: retry.

## Transactions and copy
Show signing → submitted → consensus → execution result → finalized; Accepted is not success or final. Say "GitHub attributes this work to the account that controlled it at evaluation time" and "assessed by AI validators". Never "original author", "verified identity", "certified" or "NFT".
