# Intelligent Contract Audit Report — Proof-of-Impact Badges

## REVISION 2.0.0 — external reviewer finding (read this first)
**Current source sha256:** `b9fda2740fac2fcc091c1c8a82822a210e1c299f1be3a3fa7eb95ada220ef84d` (1474 lines, 61949 bytes). Sections below were written for 1.1.0; where they describe proof of control, `control_url`, `CONTROL_LOCATION_MATCHES_HANDLE`, hashes or test counts, **this revision supersedes them**.

| ID | Sev. | Finding | Status |
|---|---|---|---|
| A-14 | **CRITICAL** | Marker accepted from arbitrary page text: a visitor comment on someone else's profile proved "control", so another person's work could earn a badge. Found by an external reviewer. This audit's A-01 fix (model judgement) did **not** close it, and the statement that no critical defect was open was wrong. | **FIXED in 2.0.0**: marker only from an owner-only field (GitHub bio or domain `/.well-known` file); evidence ownership checked by code; see `PROOF_OF_CONTROL.md`. Tests: `tests/direct/test_proof_of_control.py`; real engine: reviewer attack rejected. |

Verification of 2.0.0: `genvm-lint check` ok · Direct Mode **418 passed** (`TEST_RESULTS.txt`) · real executor 27/27 (9 + 3 on the http test build, 9 URL-scheme substitutions; 15 on the production file) · ownership/proof mutants 99–115 all killed after adding two tests (the full mutant set was not re-run on 2.0.0). ABI change: `control_url` removed from `submit_claim` and `update_evidence`; `proof_url` and `evidence_kind` added. Remaining limits: `PROOF_OF_CONTROL.md`. Decision unchanged: **BLOCKED** (not deployed; Studionet, fees and GitHub rate limits unverified).

---

**Review date:** 2026-12-22 · **Audited source:** `contracts/proof_of_impact_badges.py` v1.1.0 · **sha256:** `1363c8a82c7e349da9c3c3cd2f53fc35854815e2f2c4c52bc08175eb47562709` (1318 lines, 55772 bytes)

## 1. Executive summary
**Final decision: BLOCKED — INSUFFICIENT ACCESS OR EVIDENCE TO COMPLETE THE AUDIT.**
The source audit and local testing were completed; five defects were found and fixed (two HIGH impersonation/dispute flaws, one HIGH permanent-block flaw among them, see §16). The audit cannot be closed because the contract is **not deployed**, so source-to-deployment correspondence, multi-validator behaviour on Studionet, real model behaviour and fees are unverified. No known CRITICAL code defect is open.

**Independence caveat:** this audit was performed by the same assistant that wrote the contract. It is adversarial self-review, not an independent third-party audit; one is recommended before real reputational use.

Previous claims were not taken on trust: the baseline (hash, lint, 365 tests) was reproduced before changes. That baseline passed while still containing every defect in §16 A-01…A-05.

## 2. Scope
Contract source, storage, nondeterministic logic, LLM/web logic, lifecycle, evidence verification, error handling, deployment configuration, tests, docs. No frontend was built or modified (a written integration specification was produced for the frontend designer at the owner's request).

## 3. Repository and deployment identity
| Item | Value |
|---|---|
| Entry point | `class ProofOfImpactBadges(gl.contract.Contract)` |
| Header | `# v0.4.0` / `py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0` |
| Version control | none (not a git repository); integrity anchor = sha256 above |
| Target network | Studionet, chain id 61999, `https://studio.genlayer.com/api` |
| Deployed address / tx | **none** → correspondence **UNVERIFIED / BLOCKED** |
| CI workflows / lockfile | none; versions in §19 (`requirements.txt` is not a full lock) |

Inventory — writes: `submit_claim`, `update_evidence`, `evaluate_claim`, `challenge_claim`, `resolve_challenge`, `finalize_claim`. Views: `get_claim`, `get_marker`, `get_claim_id_by_request`, `list_claims_by_claimant`, `get_challenge`, `get_evidence_version`, `get_credential`, `get_catalog`, `get_limits`. Persistent state: `next_claim_id, claims, request_index, active_index, claimant_count, claimant_items, versions, challenges, challenger_index, credentials`. Nondeterministic blocks: two (`evaluate_claim`, `resolve_challenge`). LLM calls: one site (`_ask`). Web calls: one site (`_fetch`, `gl.nondet.web.get`). Paths that can approve: `finalize_claim` only; reject: `evaluate_claim` (consensus NOT_SUPPORTED), `resolve_challenge` (consensus SUBSTANTIATED); revoke: **none exists**.

## 4. Documentation reviewed
| Source | Status |
|---|---|
| Finality — https://docs.genlayer.com/understand-genlayer-protocol/core-concepts/optimistic-democracy/finality | read 2026-12-22 |
| Web Access — https://docs.genlayer.com/developers/intelligent-contracts/features/web-access | read (stored copy 2026-12-14) |
| Equivalence Principle (developers) | read (stored copy 2026-12-16) |
| github.com/genlayerlabs/skills (`0ff254f`): write-contract, genvm-lint, CLI and test skills | read / searched |
| Pinned SDK source (bundle v0.6.0-rc14, `py-lib-genlayer-std`) and web-module Lua (`lib-web.lua`, `genvm-web-default.lua`) | read |
| Protocol Equivalence page, Non-determinism, Error Handling, Prompt Injection, Testing, genlayer-test API, Storage, Dataclasses, Transactions, Appeals, GenVM, Tooling Setup | **NOT REVIEWED** (behaviour relied on SDK source and execution instead; treat doc conformance as UNVERIFIED) |

Discrepancies: (D1) the Web Access example uses `response.status_code`; the pinned SDK `Response` has `status` only. (D2) the Equivalence Principle page uses v0.2 names (`run_nondet_unsafe`); v0.4 has `run_nondet` (unsandboxed) and `run_nondet_default` (sandboxed). (D3) no redirect, timeout or response-size parameter is documented or exposed.

## 5. Architecture and execution flow
```mermaid
flowchart TD
  U[User tx] --> S[submit_claim: validate, id, marker, store SUBMITTED]
  S --> E[evaluate_claim: claimant only, snapshot plain data]
  subgraph ND[nondeterministic: run_nondet_default]
    L[leader: fetch, extract, commit, marker, independence, LLM] --> V[validator: check schema + recompute everything + exact equality]
  end
  E --> L
  V -->|agreed| P[post-consensus _check_eval] -->|valid| W[write result + state]
  V -->|disagree / error| N[no state change]
  W -->|SUPPORTED| R[IN_REVIEW 7d]
  W -->|INCONCLUSIVE| M[NEEDS_MORE_EVIDENCE]
  W -->|NOT_SUPPORTED| X[REJECTED]
  R --> C[challenge_claim] --> CH[CHALLENGED] --> RC[resolve_challenge: same consensus pattern]
  RC -->|NOT_SUBSTANTIATED, +48h min| R
  RC -->|SUBSTANTIATED| X
  RC -->|EVIDENCE_CHANGED| M
  R -->|deadline passed| F[finalize_claim: APPROVED + credential]
```
| Step (function) | Inputs → outputs | Storage writes | External | Errors | Kind |
|---|---|---|---|---|---|
| `submit_claim` | badge, URLs, handle, nonce → id | claim, indexes | none | `[EXPECTED]` | deterministic |
| `update_evidence` | id, URLs → version | history, claim | none | `[EXPECTED]` | deterministic |
| `_fetch` / `_extract_text` | URL → status, text | none | HTTP GET | `[TRANSIENT]` | nondeterministic |
| `_ask` + parsers | prompt → criteria/outcome | none | LLM | `[LLM_ERROR]` | nondeterministic |
| `evaluate_claim` | id → state | result, hash, commit, state, deadline | via block | above, `RESULT_INVALID` | consensus then deterministic |
| `challenge_claim` | id, reason, URL → index | challenge, claim | none | `[EXPECTED]` | deterministic |
| `resolve_challenge` | id → state | challenge, claim | via block | above, `CHALLENGE_INDETERMINATE` | consensus then deterministic |
| `finalize_claim` | id | state, credential | none | `[EXPECTED]` | deterministic |
| views | ids → dicts | none | none | `NOT_FOUND`, `BAD_PAGE`, `BAD_ADDRESS` | read |

A failed operation writes nothing: all writes follow the post-consensus check, and a `UserError` reverts. No path stores a nondeterministic result that was not compared by the validator and re-checked.

## 6. Leader/validator consensus
Interface verified in SDK source and exercised on the real executor: `validator_fn(leaders: gl.vm.Result)`; `isinstance(leaders, gl.vm.Return)` checked before `.calldata`; non-Return (UserError/VMError) → the validator re-runs; if it fails too, `_compare_user_errors` decides (identical `[EXPECTED]`, or both `[TRANSIENT]`); if it succeeds, it raises `LEADER_FAILED_VALIDATOR_OK`. VM errors and LLM errors never agree. `strict_eq` / `prompt_*` are not used.
A (receives result), B (structure), C (independent substance) are all implemented: the validator re-fetches, re-extracts, re-runs the LLM and requires canonical byte equality. D (protocol majority) is provided by the network and was **not** observed (single simulated validator).
Partial-field patterns searched (status-only, score-only, shape-only, unchecked findings/recommendations): none present — no score, summary, finding or recommendation field exists; 34 tampered-result mutations and every missing key are rejected.

## 7. Field-by-field consensus matrix (evaluation result)
| Field | Returned | Stored on-chain | Used in decisions | Independently verified | Comparison |
|---|---|---|---|---|---|
| schema_version, kind | yes | in result_json | gate | constant | exact |
| claim_id, evidence_version, badge, criteria_version | yes | result_json | binding | snapshot equality | exact |
| sources[].role | yes | result_json | ordering | yes | exact |
| sources[].status | yes | result_json | gates | re-fetch | exact |
| sources[].chars | yes | result_json | commitment | recompute | exact |
| sources[].commit | yes | result_json, `primary_commit` | change detection | recompute | exact |
| control | yes | result_json | gate | recompute | exact |
| independent_sources | yes | result_json | gate | recompute | exact |
| criteria [[id, value]] | yes | result_json | decision | own LLM run | exact, sorted |
| decision | yes | `result_decision`, state | yes | re-derived + compared | exact |
| reasons | yes | result_json | display | re-derived + compared | exact, sorted |
Challenge result: `claim_id, challenge_index, evidence_version, reason, sources[PRIMARY,CHALLENGE], primary_unchanged, outcome` — same treatment. Wallet, category and URLs are not returned by the leader: they come from the snapshot taken from storage, so a leader cannot substitute them. Fields not applicable here: confidence, trust score, risk bucket, summary, recommendations (none exist).
Canonicalisation: closed key sets; enums exact and case-sensitive; missing ≠ present; no nulls; no floats; lists in defined order; duplicates rejected; `json.dumps(sort_keys, compact, ensure_ascii)`; `result_hash` = Keccak256 of that UTF-8.

## 8. Score and threshold analysis
No scores or tolerances exist; every comparison is exact equality, so no tolerance can cross a boundary.
| Threshold | Value | Applied to | Can leader/validator straddle it? |
|---|---|---|---|
| minimum evidence text | 200 chars | each source's recomputed text | no: status must match exactly |
| body size | 400 000 B | fetched body | no |
| near-duplicate | ≥ 80 % Jaccard | independence | no: resulting count must match |
| independent sources | 1 (2 for COMMUNITY_CREATOR) | gate | no |
| review window / grace / extension | 7 d / 7 d / 48 h | transaction time (deterministic) | not nondeterministic |
| LLM reply / nesting | 1 500 chars / 3 brackets | parser | error, never agreement |

## 9. Claim identity and concurrency
Ids come from a counter allocated and stored in the submit transaction; idempotency key = Keccak256(length-prefixed claimant, badge, criteria version, canonical URL, nonce). No wallet-list diff or latest-record lookup exists. A write's return value may not be reachable from a client, so `get_claim_id_by_request` recovers the id from the same inputs.
Tests cover all ten requested cases (overlapping same/different wallet, same evidence, different badge, shared evidence, exact repeat, failed then retry, stale result, several pending claims, foreign result). Reads are public by design (no private claims). Real concurrent ordering on a network was not observed.

## 10. Evidence and web security
URL policy: HTTPS, port 443, no credentials, no IP/numeric hosts, no internal suffixes, ASCII only (IDN as punycode), fragment dropped, query sorted and kept. HTML: single forward pass with `bytes.find`, no regex; 300 KB adversarial documents < 1.5 s native and linear (WASM timing of the largest input not profiled). The body is fully received before the 400 KB cap applies: **memory protection covers parsing only**.
Network (web module of bundle v0.6.0-rc14, default policy): `check_url` (ports 80/443, TLD list) plus a resolver that drops non-global addresses. **Verified by execution:** a non-allow-listed name resolving to 127.0.0.1 was not fetched. It also rejected an untrusted TLS certificate. Redirect following and node-operator configuration are **UNVERIFIED**.
Duplicates: identical, whitespace/markup variants, banner-added syndication and 88 % near-copies on other hosts are not counted; same host never counts. Pages quoting each other and copies with > 20 % new text can count. Similarity proves nothing about origin.

## 11. Prompt injection
Prompts are built from constants; page text is one JSON string literal between lines tagged with its own hash; the output is a closed schema; the model never writes storage. Placements tested: title, body, HTML comment, meta, script/style, fake system message, JSON/delimiter closing, code block, link text, link href (stripped), 40 000+ characters of irrelevant repetition; plus extra field, invalid enum, empty, malformed, duplicate keys. There is no free-text explanation field, so "decision contradicting explanation" cannot occur.
**Limit:** tests use a scripted model. They prove structure and that code derives the decision; they do **not** prove a real model cannot be persuaded. UNVERIFIED on real models.

## 12. Error handling
| # | Scenario | Result | Test |
|---|---|---|---|
|1|all 5xx|revert `[TRANSIENT]`, unchanged|test_all_transient_failures…|
|2|timeouts/DNS|same|test_network_level_failures…|
|3|one source ok, one failing|whole evaluation reverts|…[extra-*]|
|4|leader fails, validator ok|disagree|test_leader_failure_is_never_agreed_with|
|5|leader ok, validator fails|disagree|test_validator_disagrees_when_it_cannot_reproduce|
|6|different HTTP status|disagree|same|
|7,8|malformed / invalid schema|`[LLM_ERROR]`, nothing stored|test_malformed_llm_output…|
|9|LLM execution failure|`[LLM_ERROR]`|test_network_level_failures…|
|10|unexpected exception in validator|never agrees by comparator rules|**PARTIAL** (comparator unit test only)|
|11|GenVM error|VM errors never agree|**PARTIAL** (not reproduced)|
|12,13|retry after failure|same claim id, no duplicate|test_all_transient_failures…|
|14|evidence becomes available|evaluates normally|same; F3/F4 tests|
Business categories: invalid input `[EXPECTED]`; permanent source failure (3xx/4xx/type/size) → `INCONCLUSIVE`; insufficient evidence → `NEEDS_MORE_EVIDENCE`; temporary → retryable; consensus disagreement → no write.

## 13. Lifecycle and finality
Application window ≠ protocol appeal window; the contract hardcodes neither committee size nor appeal duration and does not claim to read finality. Per the finality documentation, *Accepted* is provisional, a successful appeal can force recomputation of later transactions of the same contract, and an accepted receipt may contain an error. Therefore an `APPROVED` read is final only when the writing transaction is `Finalized`; clients must check status **and** execution result. Credential issuance happens at acceptance (open item A-08); the protocol's on-finalization messages could be studied to gate it, but that was not implemented or verified.
Third-party "resolved" pages do not change state. Appeals, recomputation, accepted-not-finalised behaviour: **NOT TESTABLE locally**.

## 14. Storage and constructor
`u256`, `str`, `Address` fields only in `@gl.storage.allow` dataclasses; `gl.storage.TreeMap` with explicit types; no Python `list`/`dict` persisted; no raw pages or prompts stored (URLs, handle, hashes, a ≈1 KB result). Growth: each record is paid by its writer; challenges are no longer capped but are only fetched by index (no loops). Constructor: no arguments, sets `next_claim_id = 0`; no keys, owner or external dependency. Real executor: deploy, constructor, storage layout verified.

## 15. Badge business logic
| Badge | Criteria (all must be MET) | Independent sources |
|---|---|---|
| LIVE_BUILDER | attributable, control-handle match, not parked, real implementation, substantive product | 1 |
| OPEN_SOURCE_CONTRIBUTOR | attributable, control-handle match, accepted/merged, identifiable, substantive change | 1 |
| TECHNICAL_AUTHOR | attributable, control-handle match, not promotional, original authorship, substantive technical | 1 |
| SECURITY_RESEARCHER | attributable, control-handle match, disclosure, identifiable finding, no sensitive details, substantive report | 1 |
| COMMUNITY_CREATOR | attributable, control-handle match, repeated, substantive, organiser/educator role, not follower count | 2 |
Rejection: any criterion CONTRADICTED. Insufficient: NOT_MET/INDETERMINATE/gate failure. Observed facts (status, hashes, marker) are separate from inferences (criteria). No identity, ownership or ERC-721/5192 claim. **Revocation: not implemented** (A-07). Community-created badges: not supported; the catalog is fixed in source.

## 16. Findings
| ID | Sev. | Title / location | Scenario and impact | Status / fix / test | Remaining risk |
|---|---|---|---|---|---|
|A-01|HIGH|Control proof not bound to the handle — `_run_evaluation`|Submit another person's evidence and handle, publish own marker on any page; the model never saw that page → badge for someone else's work|**FIXED**: criterion `CONTROL_LOCATION_MATCHES_HANDLE`, control page sent to the model; `test_impersonation…`|Relies on model judgement|
|A-02|HIGH|Dead challenger URL blocks a claim forever — `_run_challenge`|One challenge with a URL answering 503: every resolution reverts; approval impossible|**FIXED**: after 7 days it is `UNREACHABLE` → not substantiated (dead primary → new evidence needed); `test_dead_challenger_url…`|Persistent LLM failure/INDETERMINATE (A-09)|
|A-03|HIGH|Challenge cap lets a claimant immunise a claim — `challenge_claim`|3 sybil challenges exhaust the cap; honest challengers locked out|**FIXED**: no global cap; ≥ 48 h after a failed challenge; per-version challenger slot; `test_failed_challenge_leaves…`|Paid sybils can delay approval|
|A-04|MEDIUM|Claim stranded in SUBMITTED — `update_evidence`|Typo or permanently unreachable URL could never be corrected|**FIXED**: update allowed from SUBMITTED; `test_unreachable_url…`|version cap 5|
|A-05|LOW|Marker recomputed in read context — `get_marker`|If read-context address/chain differ on a network, the shown marker would never verify (unverified)|**FIXED**: stored at submission; `test_marker_is_stored…`|—|
|A-06|MEDIUM|No re-verification at finalisation — `finalize_claim`|Evidence changes after review; unchallenged claim is approved on the old commitment|OPEN: show evaluation commit/time; consider re-verification|accepted|
|A-07|MEDIUM|No revocation procedure|A wrongly approved credential cannot be withdrawn|OPEN (design decision needed)|reputational|
|A-08|MEDIUM|State changes at Accepted, not Finalized|Appeal may recompute|OPEN: client waits for Finalized|protocol|
|A-09|MEDIUM|INDETERMINATE / repeated LLM failure keeps a claim CHALLENGED|Ambiguous or hostile challenge page|OPEN by design (uncertainty never approves)|liveness|
|A-10|MEDIUM|Commitment and near-duplicate use a 6 000-char prefix|Same-length edit beyond it is invisible|OPEN, tested|—|
|A-11|MEDIUM|Redirect and node web policy unverified|SSRF via redirect on some configuration|OPEN|verify on Studionet|
|A-12|LOW|LLM nesting guard counted only `{`|No exploit found|FIXED earlier; tests|—|
|A-13|INFO|Public marker and public reads|By design|—|—|
Exploitability: A-01/A-02/A-03 were reachable by any wallet with ordinary transactions.

## 17. Changes made (v1.0.0 → v1.1.0)
New criterion in all rubrics and CONTROL block in the prompt; `marker` stored and exposed by `get_claim`; `update_evidence` also from SUBMITTED; challenge grace period 7 d with `UNREACHABLE` status; global challenge cap removed (`TOO_MANY_CHALLENGES` gone); 48 h minimum window after a failed challenge; one challenge per challenger **per evidence version**; `get_limits` keys changed. Compatibility: `get_catalog` criteria lists, `get_claim` (+`marker`), `get_limits` (−`max_challenges_per_claim`, +`challenge_grace_seconds`, +`challenge_extension_seconds`). Method names and signatures unchanged. No deployed instance to migrate.

## 18. Tests added
`tests/direct/test_audit_fixes.py` (findings A-01…A-05 and five injection placements), updated lifecycle/consensus tests, real-engine scripts, mutants for each fix.

## 19. Commands and results
Python 3.12.3 · genlayer-test 0.30.0 · genlayer-py 0.19.2 · genvm-linter 0.12.0rc1 · bundle v0.6.0-rc14 · `export GENVM_VERSION=v0.6.0-rc14`
| Command | Result |
|---|---|
|`genvm-lint check contracts/proof_of_impact_badges.py --json`|exit 0, ok, 15 methods, 0 ctor params (`lint`, `validate` included; `typecheck` not run)|
|`python -m pytest tests/direct -v`|**384 passed**, 0 failed, 0 skipped — every test name in `docs/TEST_RESULTS.txt`|
|`python tools/mutation_runner.py … tools/mutants_poi.py`|104 mutants. Indices 0–92 run on v1.0.x: 88 killed, 5 analysed equivalents; 93–103 and 12 critical earlier ones re-run on v1.1.0 revisions: all killed. **Not a full re-run on the final hash.**|

## 20. Direct Mode
384/384. Direct Mode mocks web and model and does not emulate the validator sandbox or multiple validators.

## 21. Studio Mode and real engine
**Studio Mode: NOT RUN** (no access to Studionet from the audit environment).
Real GenVM executor (local), real web and LLM modules, scripted LLM provider, one simulated validator:
- production contract (https): 15/15 deterministic checks + `#get-schema` (saved as `docs/contract_schema.json`);
- test build differing in exactly 5 URL-scheme lines (http/80, because the web module trusts only its bundled TLS roots): 14/14 — leader evaluation, validator agreement, disagreement on one criterion and on changed content, 503, 404, malformed output, SSRF block, challenge and resolution.
The 7-day grace path was not run on the real engine (fixed harness clock).

## 22. Source-to-deployment verification
| Network | Studionet (intended) |
|---|---|
|Chain id / RPC|61999 / https://studio.genlayer.com/api (not queried)|
|Contract address, tx, date|none|
|Source revision / sha256|no VCS / `1363c8a82c7e349da9c3c3cd2f53fc35854815e2f2c4c52bc08175eb47562709`|
|Runner|py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0|
|SDK / CLI|see §19 / CLI not installed|
|Correspondence proven|**NO — BLOCKED**|
Method to close: deploy the file whose hash is above, then compare `genlayer code <address>` with it and `genlayer schema` with `contract_schema.json` (procedure in DEPLOYMENT.md).

## 23. Residual risks
A-06…A-11, real-model manipulation, Sybil identities, no legal identity/ownership proof, Unicode homoglyphs (no NFKC), unprofiled fees, undetermined consensus and appeals.

## 24. Release gates
| Gate (fail if true) | State |
|---|---|
|Validators don't inspect leader result / schema only|clear (verified locally and on real executor)|
|Decision findings or recommendations unchecked; contradictions pass|clear|
|Score tolerance crosses threshold|clear (no scores)|
|Claim identity from list differences; stale claim selectable|clear|
|Audited source not associable with deployment|**OPEN — BLOCKS**|
|Prompt injection changes decision|structurally clear; real model **UNVERIFIED**|
|Irrelevant excerpts accepted|model-dependent: **UNVERIFIED**|
|Identical cross-host content counted|clear|
|Temporary failure decides permanently|clear (grace path never approves or rejects by itself; it returns the claim to review after 7 days)|
|Third party finalises prematurely|clear|
|Unbounded/pathological HTML|clear (native; WASM unprofiled)|
|Missing/failing critical tests|none failing; appeals/finality untestable|
|Constructor needs external data|clear|
|Unverified critical runtime/API assumptions|**OPEN**: fees, Studionet behaviour, redirect handling|

## 25. Recommendation
**BLOCKED — INSUFFICIENT ACCESS OR EVIDENCE TO COMPLETE THE AUDIT.**
Frontend **design** can proceed against `docs/FRONTEND_INTEGRATION_SPEC.md`. Frontend **integration/launch** should wait until: (1) the owner deploys to Studionet and source/schema correspondence is confirmed; (2) one real claim goes through submit → evaluate → challenge → resolve; (3) fees are estimated; (4) decisions on A-06 and A-07.
