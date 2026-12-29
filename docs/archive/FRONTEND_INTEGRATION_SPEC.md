# Frontend Integration Specification — Proof-of-Impact Badges (contract 2.0.0)

> Give this file and `contract_schema.json` to the frontend designer. **Do not invent methods, fields or states.** It replaces any 1.x version: the signatures changed.
> Source sha256 `b9fda2740fac2fcc091c1c8a82822a210e1c299f1be3a3fa7eb95ada220ef84d`. **Not deployed**: make the contract address a configuration value.

## 0. Brief
Web frontend for a GenLayer Intelligent Contract issuing wallet-bound, non-transferable badges from public evidence. No admin, no transfer, no revocation, no payment to the contract (only network fees), no file upload, no NFT. Never present a badge as proof of legal identity or originality.

## 1. Network
Studionet · chain id `61999` · RPC `https://studio.genlayer.com/api` · explorer `https://explorer-studio.genlayer.com` · `genlayer-js` 2.0.0. Every write needs an estimated fee passed as `fees: { distribution, feeValue }`; reads are free.

## 2. Screens
Catalog · New-claim wizard (badge → evidence type → URL → handle → submit → **publish proof** → evaluate) · My claims · Claim detail (timeline, result, challenges) · Public credential · Challenge form.

## 3. Writes
| Method | Returns | Who | State |
|---|---|---|---|
| `submit_claim(badge str, primary_url str, extra_urls list[str], handle str, nonce str)` | claim id | anyone | — |
| `update_evidence(claim_id int, primary_url str, extra_urls list[str])` | version | claimant | SUBMITTED, NEEDS_MORE_EVIDENCE |
| `evaluate_claim(claim_id int)` | state | claimant | SUBMITTED (slow: web + AI) |
| `challenge_claim(claim_id int, reason str, evidence_url str)` | index | not the claimant | IN_REVIEW before deadline |
| `resolve_challenge(claim_id int)` | state | anyone | CHALLENGED (slow) |
| `finalize_claim(claim_id int)` | none | anyone | IN_REVIEW at/after deadline |
Return values may not reach the client (UNVERIFIED): re-read state. Recover a new id with `get_claim_id_by_request(address, badge, primary_url, nonce)`; generate and store the nonce before sending. Identical resubmission returns the same claim.

## 4. Views
- `get_claim(id)` → `claim_id, claimant, badge, criteria_version, state, handle, marker, evidence_version, primary_url, proof_url, evidence_kind, extra_urls[], primary_commit, result_decision, result_json, result_hash, submitted_at, review_deadline, challenge_count, open_challenge, finalized_at`
- `get_marker(id)`, `get_claim_id_by_request(claimant, badge, primary_url, nonce)`, `list_claims_by_claimant(claimant, offset, limit≤50)`
- `get_challenge(id, index)` → `claim_id, index, challenger, reason, evidence_url, evidence_version, state, created_at, resolved_at, result_json`
- `get_evidence_version(id, version)` → `claim_id, version, primary_url, proof_url, extra_urls[], primary_commit, result_decision, result_hash`
- `get_credential(id)` → `claim_id, claimant, badge, criteria_version, evidence_commit, result_hash, issued_at, status`
- `get_catalog()` → `…, badges{B:{criteria[], min_independent_sources, evidence_kinds[]}}, challenge_reasons[]`
- `get_limits()`
No "list all" view: iterate ids up to `total_claims` or index off-chain.

## 5. Evidence types (drive the wizard from `evidence_kinds`)
| Badge | Accepted primary evidence |
|---|---|
| LIVE_BUILDER | a page on your own domain (`DOMAIN_PAGE`) |
| OPEN_SOURCE_CONTRIBUTOR | `https://github.com/<owner>/<repo>/pull/<n>` — merged, authored by you, repository not yours |
| TECHNICAL_AUTHOR, SECURITY_RESEARCHER, COMMUNITY_CREATOR | your own domain, or `https://github.com/<you>/<repo>` (not a fork) |
COMMUNITY_CREATOR also needs ≥1 extra URL on a different site with different content.
`handle`: for GitHub evidence it must be the GitHub username; for domain evidence it is a display name and **must not be shown as verified**. URLs: https, ≤512 chars, no query on GitHub URLs, no IPs/localhost. `extra_urls` 0–2. `nonce` ≤32.

## 6. Publishing the proof (critical step; show `proof_url` and `marker` with copy buttons)
- `DOMAIN_PAGE`: "Create the plain-text file `/.well-known/poi-badge.txt` on your site containing exactly this code on its own line." `proof_url` is that file. Social profiles, comments and pages you do not control cannot work.
- GitHub: "Add this code to your GitHub **bio** (Settings → Public profile), separated by spaces." `proof_url` is the API record the contract reads.
The user may remove it after evaluation finishes. Then call Evaluate.

## 7. States
SUBMITTED (Evaluate, Edit) · IN_REVIEW (Challenge / Finalize after deadline) · CHALLENGED (Resolve) · NEEDS_MORE_EVIDENCE (Edit, max 5 versions) · APPROVED (credential) · REJECTED (terminal). `review_deadline` can move later after a failed challenge.

## 8. Results (`result_json`)
`decision` SUPPORTED/NOT_SUPPORTED/INCONCLUSIVE; `control` PROVEN/NOT_FOUND; `criteria [[id, MET|NOT_MET|CONTRADICTED|INDETERMINATE]]` (empty = not evaluated); `sources[{role: PRIMARY|CONTROL|EXTRA1|EXTRA2, status, chars, commit}]` with status `OK|HTTP_3XX|HTTP_4XX|TOO_LARGE|TOO_SHORT|UNSUPPORTED_TYPE|NOT_OWNED|NOT_MERGED`; `reasons` `CONTROL_NOT_PROVEN|SOURCE_UNUSABLE|INSUFFICIENT_INDEPENDENT_SOURCES|CRITERION_*`. Friendly text for NOT_OWNED ("this account did not author / does not own this") and NOT_MERGED.

## 9. Errors
`[EXPECTED]`: `BAD_BADGE, BAD_HANDLE, BAD_NONCE, BAD_URL, BAD_EXTRAS, DUPLICATE_URL, UNSUPPORTED_EVIDENCE, EVIDENCE_KIND_NOT_ALLOWED, HANDLE_MISMATCH, OWN_REPOSITORY, ACTIVE_CLAIM_EXISTS, REJECTED_EVIDENCE_REUSE, NOT_FOUND, NOT_CLAIMANT, BAD_STATE, TOO_MANY_VERSIONS, CHALLENGE_PENDING, WINDOW_CLOSED, SELF_CHALLENGE, BAD_REASON, CHALLENGE_EVIDENCE_IS_CLAIM_EVIDENCE, ALREADY_CHALLENGED, CHALLENGE_INDETERMINATE, WINDOW_OPEN, ALREADY_FINAL, BAD_ADDRESS, BAD_PAGE, BAD_TIME, RESULT_INVALID`.
`[TRANSIENT]` (site or GitHub rate limit; nothing changed; retry later) and `[LLM_ERROR]` (retry).

## 10. Transactions
Show signing → submitted → consensus → execution result → finalized. Accepted is neither success nor final. An APPROVED badge is "provisional" until Finalized.

## 11. Copy rules
Say "control of this domain / GitHub account at evaluation time" and "assessed by AI validators". Never "verified identity", "original author", "certified", "NFT". State that there is no revocation and evidence is not re-checked at finalization.
