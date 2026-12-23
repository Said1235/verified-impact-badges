# Frontend Integration Specification — Proof-of-Impact Badges (contract v1.1.0)

> Hand this file and `contract_schema.json` to the frontend designer. It describes the contract as it is. **Do not invent methods, fields or states.**
> Source sha256 `1363c8a82c7e349da9c3c3cd2f53fc35854815e2f2c4c52bc08175eb47562709`. **Not deployed yet**: there is no contract address; make it a configuration value. Items marked UNVERIFIED must be checked on Studionet.

## 0. Brief to paste to the designer
Design a web frontend for a GenLayer Intelligent Contract that issues wallet-bound, non-transferable "impact badges" from public evidence. Use only the ABI, states and rules below. There is no admin, no transfer, no revocation, no payment to the contract (only network fees), no file upload, and no ERC-721 token. Never present a badge as proof of legal identity or ownership.

## 1. Network
Studionet · chain id `61999` · RPC `https://studio.genlayer.com/api` · explorer `https://explorer-studio.genlayer.com` · SDK `genlayer-js` 2.0.0 (per the 23-Nov-2026 Studio announcement; verify current version). Every deploy/write needs a fee: estimate (`estimateTransactionFees` / `estimateTransactionFeesForWrite`) and pass `fees: { distribution, feeValue }`. Reads are free calls.

## 2. Screens (suggested)
1. Catalog: badges and criteria (`get_catalog`). 2. New claim wizard: badge → evidence → handle → submit → publish marker → evaluate. 3. My claims (paginated). 4. Claim detail with timeline, result, challenges. 5. Public credential page by claim id. 6. Challenge form.

## 3. Write methods
| Method (params in order) | Returns | Who | Allowed state | Uses web/LLM |
|---|---|---|---|---|
| `submit_claim(badge str, primary_url str, control_url str, extra_urls list[str], handle str, nonce str)` | claim id int | anyone | — | no |
| `update_evidence(claim_id int, primary_url str, control_url str, extra_urls list[str])` | new version int | claimant | SUBMITTED, NEEDS_MORE_EVIDENCE | no |
| `evaluate_claim(claim_id int)` | new state str | claimant | SUBMITTED | **yes** (slow, simulate fees for this call) |
| `challenge_claim(claim_id int, reason str, evidence_url str)` | challenge index int | anyone except claimant | IN_REVIEW, before deadline | no |
| `resolve_challenge(claim_id int)` | new state str | anyone | CHALLENGED | **yes** |
| `finalize_claim(claim_id int)` | none | anyone | IN_REVIEW, at/after deadline | no |

Write return values may not be exposed to the client (UNVERIFIED). Always re-read state. To recover a new claim id call `get_claim_id_by_request(address, badge, primary_url, nonce)` — so generate a random nonce (≤32 chars) per submission and **store it before sending**. Re-sending identical inputs returns the same claim (safe retry). The challenge index is `get_claim(id).open_challenge` after the write.

## 4. Views
- `get_claim(claim_id)` → `claim_id, claimant ("0x…"), badge, criteria_version, state, handle, marker, evidence_version, primary_url, control_url (equals primary_url when no separate page), extra_urls[], primary_commit, result_decision, result_json (JSON string, may be ""), result_hash, submitted_at, review_deadline (0 until IN_REVIEW), challenge_count, open_challenge (0 = none), finalized_at` (times are unix seconds)
- `get_marker(claim_id)` → `"poi1-<32 hex>"`
- `get_claim_id_by_request(claimant str, badge, primary_url, nonce)` → int
- `list_claims_by_claimant(claimant str, offset int, limit int ≤50)` → int[]
- `get_challenge(claim_id, index)` → `claim_id, index, challenger, reason, evidence_url, evidence_version, state (OPEN|SUBSTANTIATED|NOT_SUBSTANTIATED|SUPERSEDED), created_at, resolved_at, result_json` (indexes start at 1, up to challenge_count)
- `get_evidence_version(claim_id, version)` → archived previous evidence: `claim_id, version, primary_url, control_url, extra_urls[], primary_commit, result_decision, result_hash`
- `get_credential(claim_id)` → `claim_id, claimant, badge, criteria_version, evidence_commit, result_hash, issued_at, status ("ACTIVE")`; fails with NOT_FOUND if not issued
- `get_catalog()` → `contract_version, criteria_version, schema_version, badges{BADGE:{criteria[], min_independent_sources}}, challenge_reasons[]`
- `get_limits()` → `review_window_seconds, challenge_grace_seconds, challenge_extension_seconds, max_evidence_versions, max_extra_urls, page_size_max, max_url_chars, max_handle_chars, max_nonce_chars, max_body_bytes, min_text_chars, max_source_text_chars, near_duplicate_percent, total_claims`

There is no "list all claims" or "list all credentials" view. A public directory needs an off-chain indexer or iteration by id from 1 to `total_claims` (paginate client-side).

## 5. Input rules (validate client-side, the contract is authoritative)
- Badges: `LIVE_BUILDER`, `OPEN_SOURCE_CONTRIBUTOR`, `TECHNICAL_AUTHOR`, `SECURITY_RESEARCHER`, `COMMUNITY_CREATOR` (**needs at least one extra URL on a different site with different content**).
- URLs: `https://` only, ≤512 ASCII chars, no user:password, port 443 only, a real domain (no IPs, localhost, `.local`, `.internal`…). The contract normalises them; show the stored value.
- `control_url`: send `""` to use the primary page. `extra_urls`: 0–2, distinct from primary and control.
- `handle`: 1–64 chars, no control characters. `nonce`: 0–32 chars.
- Challenge reasons: `FAKE_EVIDENCE, FALSE_ATTRIBUTION, MIRRORED_CONTENT, NOT_SUBSTANTIVE, PLAGIARISM`; evidence URL must differ from the claim's primary URL. No free-text reason exists.

## 6. Proof of control — the key user instruction
After `submit_claim`, show the marker with a copy button and: **"Publish this exact code on a page only you can edit and that shows your handle (your profile, bio, gist or own site). It can be the evidence page itself or the control URL you gave."** A marker on an unrelated page will not pass (`CONTROL_LOCATION_MATCHES_HANDLE`). The page must be publicly readable as text/HTML without login or JavaScript rendering. Then the user presses Evaluate.

## 7. States → what the UI shows and offers
| State | Meaning | Actions |
|---|---|---|
| SUBMITTED | waiting for marker/evaluation | claimant: Evaluate, Edit evidence |
| IN_REVIEW | evaluation supported; challenge window running | others: Challenge (before deadline); anyone: Finalize (at/after deadline) |
| CHALLENGED | one challenge open | anyone: Resolve |
| NEEDS_MORE_EVIDENCE | inconclusive | claimant: Edit evidence (max 5 versions), then Evaluate again |
| APPROVED | credential issued | view credential |
| REJECTED | terminal | none; the same URL cannot be resubmitted by that wallet for that badge |
The deadline can move **later** after a failed challenge (at least 48 h remain): always re-read `review_deadline`.

## 8. Rendering a result (`result_json`)
`decision`: SUPPORTED / NOT_SUPPORTED / INCONCLUSIVE. `control`: PROVEN / NOT_FOUND. `independent_sources` int. `criteria`: `[[id, MET|NOT_MET|CONTRADICTED|INDETERMINATE]]` (empty when a gate failed; say "not evaluated"). `sources[]`: `{role: PRIMARY|CONTROL|EXTRA1|EXTRA2, status: OK|HTTP_3XX|HTTP_4XX|TOO_LARGE|TOO_SHORT|UNSUPPORTED_TYPE, chars, commit}`. `reasons[]`: `CONTROL_NOT_PROVEN, SOURCE_UNUSABLE, INSUFFICIENT_INDEPENDENT_SOURCES, CRITERION_NOT_MET, CRITERION_CONTRADICTED, CRITERION_INDETERMINATE`. Challenge `result_json`: `outcome, primary_unchanged, sources[]` (a source may be `UNREACHABLE`). Write friendly English text for every code; there is no explanation text on-chain.

## 9. Errors (string prefixes)
`[EXPECTED] CODE` — fix the input or state, do not auto-retry: `BAD_BADGE, BAD_HANDLE, BAD_NONCE, BAD_URL, BAD_EXTRAS, DUPLICATE_URL, ACTIVE_CLAIM_EXISTS, REJECTED_EVIDENCE_REUSE, NOT_FOUND, NOT_CLAIMANT, BAD_STATE, TOO_MANY_VERSIONS, CHALLENGE_PENDING, WINDOW_CLOSED, SELF_CHALLENGE, BAD_REASON, CHALLENGE_EVIDENCE_IS_CLAIM_EVIDENCE, ALREADY_CHALLENGED, CHALLENGE_INDETERMINATE, WINDOW_OPEN, ALREADY_FINAL, BAD_ADDRESS, BAD_PAGE, BAD_TIME, RESULT_INVALID`
`[TRANSIENT] SOURCE_UNAVAILABLE | SOURCE_UNREACHABLE` — a site failed; nothing changed; offer "Try again later". If it persists, offer Edit evidence. (A challenge with a dead source resolves after 7 days.)
`[LLM_ERROR] …` — the evaluation model failed; nothing changed; offer retry.

## 10. Transaction handling (required)
Show separate stages: signing → submitted → consensus (pending/accepted/undetermined) → execution result → finalized. **Accepted ≠ success and ≠ final**: check the execution result, and label an APPROVED badge "provisional" until the transaction is Finalized (appeals can recompute). `Undetermined` = nothing changed; offer retry. After any write, poll the transaction, then re-read `get_claim`. Disable double-submits, but retries are safe.

## 11. Honesty rules for UI copy
Say "evidence observed at evaluation time", "control of a public page", "assessed by AI validators against a fixed rubric". Never say "verified identity", "owner", "certified", or "NFT". Show criteria version, evaluation evidence links and commit hash on credential pages. Warn that evidence is not re-checked at finalization and there is no revocation. Warn security researchers not to submit pages exposing exploit details or private data.

## 12. Changes versus the earlier v1.0.0 build
New criterion `CONTROL_LOCATION_MATCHES_HANDLE` in every badge; `get_claim` has `marker`; `update_evidence` also works in SUBMITTED; no challenge cap (`TOO_MANY_CHALLENGES` removed); `get_limits` has `challenge_grace_seconds`/`challenge_extension_seconds` instead of `max_challenges_per_claim`; deadline extends after failed challenges; a wallet can challenge again after the claimant changes evidence.

## 13. Verify on Studionet before launch (UNVERIFIED)
Real fees; whether write return values are readable; real model agreement rate and latency; whether the web module follows redirects and can read the target sites (GitHub, Medium, X may block or need JavaScript).
