# Threat model

> **2.0.0:** proof of control and evidence ownership changed; `PROOF_OF_CONTROL.md` supersedes any statement here about `control_url`, page-text markers or signatures.

Status: **M** mitigated and enforced in code with a test · **P** partially mitigated · **R** residual risk depends on infrastructure or cannot be tested here · **N** not applicable/not implemented. Likelihood/impact are not scored numerically; any row marked P or R is an open risk, not a closed one.

Attack path pattern for every row: attacker-controlled input (URL, page, handle, timing, wallet) → deterministic gate → consensus-bound result → state write. A threat is called mitigated only where a code path rejects it and a test exercises that path.

| # | Threat | Status | Mitigation (as implemented) | Regression test | Residual risk |
|---|---|---|---|---|---|
| 1 | Sybil claims | P | Marker is claim-bound but wallets are free; no identity layer. | — | Residual: one person, many wallets. |
| 2 | Duplicate claims | M | Idempotency key + active-claim index. | test_uniqueness_rules, test_retry_after_uncertain_outcome | — |
| 3 | Cross-wallet evidence reuse | P | Allowed (shared work) but each wallet needs its own marker and the ATTRIBUTABLE criterion for its handle. | test_claim_ids_are_exact…, test_two_wallets_with_the_same_evidence… | LLM attribution is judgement. |
| 4 | Shared-project contributors | M | Not blocked by a global one-URL-one-wallet rule. | same | — |
| 5 | Plagiarism | P | Challenge reason PLAGIARISM judged against the primary evidence. | test_challenge_outcomes | No automatic cross-web plagiarism detection. |
| 6 | False attribution | P | ATTRIBUTABLE_TO_CLAIMANT criterion + FALSE_ATTRIBUTION challenge. | test_every_badge… | Depends on the handle appearing in evidence. |
| 7 | Fake ownership claims | P | Marker proves control of a location only. | test_missing_or_foreign_marker… | Not legal ownership. |
| 8 | Wallet/profile mismatch | P | Marker binds wallet↔public location; handle is unverified text. | same | Handle spoofing possible if control page is not the identity page. |
| 9 | Replayed control challenges | M | Marker includes claim id, claimant, contract, chain. | test_missing_or_foreign_marker… | Marker is public by design. |
| 10 | Reused nonce | M | Same key returns the same claim; different nonce + same evidence reverts. | test_retry… | — |
| 11 | URL normalisation bypass | M | Canonical form; REJECTED evidence stays blocked. | test_url_*, test_rejected_evidence… | Query-string variation yields a distinct URL. |
| 12 | URL parser ambiguity | M | Backslash, @, %, ports, IDN, control chars rejected; fuzzed. | test_url_rejections, fuzz | — |
| 13 | SSRF | P | Contract rejects IP literals, internal suffixes, odd ports. Real web module (source-read, rc14): `check_url` (ports 80/443, TLD allow-list) and an SSRF-guarded resolver for non-allow-listed hosts. | source guards; real-engine source review | Node-operator configurable; end-to-end NOT VERIFIED here. |
| 14 | DNS rebinding | R | Relies on the module's resolver guard. | — | NOT VERIFIED end-to-end. |
| 15 | Redirect to private network | R | Redirect handling of the fetch layer not verified; 3xx surfaced as unusable. | test_unusable_primary…[301] | Unknown if the module follows redirects. |
| 16 | Cloud metadata | M | IP literals and `.internal` rejected; resolver guard (source). | test_url_rejections | As above. |
| 17 | Prompt injection | M | Contract-built prompt, JSON-literal page text, hash-tagged boundaries, closed output schema. | test_hostile_page_stays_data… | Real-model resistance NOT VERIFIED. |
| 18 | Delimiter injection | M | Boundary tag = Keccak of the content. | test_prompt_boundary_tag… | — |
| 19 | LLM hallucination | P | Enumerated rubric; validators must reproduce exactly. | consensus tests | Not eliminated. |
| 20 | Malformed LLM output | M | Strict parser; 27 cases. | test_malformed_llm_output… | — |
| 21 | Leader/validator divergence | M | Full-field canonical equality. | test_validator_disagrees… | — |
| 22 | Partial-field validation | M | No field is stored that is not compared. | test_any_tampered…, test_missing_field… | — |
| 23 | Score-threshold errors | N | No scores. Integer thresholds boundary-tested. | test_near_duplicate_boundary, test_min_text_boundary, community 1/2 | Threshold values are heuristics. |
| 24 | Stale candidate reuse | M | Result bound to claim id + evidence version; post-consensus check. | test_stale_result…, test_post_consensus… | — |
| 25 | Concurrent submissions | M | Counter-allocated ids; idempotency. | test_claim_ids_are_exact… | Direct Mode simulates ordering only. |
| 26 | Duplicate tx execution | M | BAD_STATE / ALREADY_FINAL. | test_repeating_every_write… | — |
| 27 | Retry-induced duplication | M | Idempotent submit; transient errors write nothing. | test_all_transient_failures… | — |
| 28 | Claim-ID miscorrelation | M | Snapshot-bound result + post-consensus check. | test_post_consensus_check_blocks… | — |
| 29 | Unbounded storage growth | P | ≤5 versions per claim; challenges paid by their writers, read by index only. | limits tests | Claims per wallet unbounded (fee-limited). |
| 30 | Unbounded loops | M | Only loop over records is the ≤50 page. | test_pagination… | — |
| 31 | Large HTML | M | Body cap 400 KB; linear parser. | test_hostile_300kb_html_is_bounded | WASM timing not profiled; network receives the whole body before the cap. |
| 32 | Quadratic regex | M | No regex in the contract (guard test). | test_forbidden_constructs… | — |
| 33 | Huge attributes | M | Skipped in one pass. | hostile tests | — |
| 34 | Unicode normalisation | R | No NFKC; handle/homoglyphs unnormalised. | — | Known gap. |
| 35 | Identical content across hosts | M | Token-set similarity ≥ 80 % not counted. | test_mirrored_content… | Larger added text defeats it. |
| 36 | Irrelevant excerpts | P | ≥200 chars gate + rubric. | test_min_text_boundary | LLM judgement. |
| 37 | Source changes between validator requests | M | Commit mismatch ⇒ disagreement. | test_validator_disagrees…[evidence_content_changed] | Liveness cost. |
| 38 | Temporary HTTP failures | M | [TRANSIENT], state unchanged. | test_all_transient_failures… (6 statuses × 3 roles) | — |
| 39 | All-source 5xx | M | Same. | same | — |
| 40 | Timeouts / DNS failure | M | NondetException ⇒ [TRANSIENT]; observed on the real engine when the module cannot fetch. | test_network_level_failures…, real engine INFO line | — |
| 41 | LLM provider outages | P | [LLM_ERROR], state unchanged; total outage is a framework-level fatal error. | test_network_level_failures… | Framework behaviour not verified here. |
| 42 | Immediate third-party resolution | M | Outcome only from consensus on evidence. | test_third_party_declaring… | — |
| 43 | Premature finalisation | M | Deadline guard. | test_finalization_deadline_boundaries… | — |
| 44 | Repeated challenges | M | One per challenger per evidence version; no global cap. | test_challenge_validation_and_spam_protection | — |
| 45 | Challenge spam | P | One open at a time, 48 h after a failed one, 7-day grace for dead URLs; no bond. | same | Paid sybils can delay approval; INDETERMINATE blocks. |
| 46 | Malicious administrators | M | No admin exists. | test_no_transfer_admin_upgrade… | — |
| 47 | Unauthorised transitions | M | Full matrix. | test_complete_transition_matrix | — |
| 48 | Criteria-version manipulation | M | Version stored per claim; criteria are source constants. | catalog tests | A criteria change needs a new contract. |
| 49 | Replay of old evidence | P | Versions archived; commits compared. | test_evidence_version_cap… | Legitimately reusable content. |
| 50 | Privacy leakage | P | No content stored. | — | URLs are public. |
| 51 | Sensitive vulnerability disclosures | P | Rubric criterion only. | — | Cannot prevent. |
| 52 | Storage serialisation errors | M | cloudpickle check on every nondet function; real-engine storage. | check_pickling, poi_check.py | — |
| 53 | Fee exhaustion | R | Not profiled. | — | NOT VERIFIED. |
| 54 | Expensive branches | P | All inputs bounded. | — | Worst case not profiled. |
| 55 | Transaction execution errors | M | Classified. | unit comparator tests | — |
| 56 | Undetermined consensus | R | No state change on failure; cannot be simulated locally. | — | NOT TESTABLE. |
| 57 | Protocol appeals | R | Not observable in-contract. | — | See STATE_MACHINE. |
| 58 | Contract upgrade risks | N | No upgrade mechanism. | guard test | — |
| 59 | Source/deployment mismatch | P | sha256 + schema compare procedure. | DEPLOYMENT.md | Not executed (not deployed). |
| 60 | Unsupported runtime behaviour | P | Executor rc14 real-engine run 15/15. | poi_check.py | Studionet itself not tested. |

Additional threats found during research: (61) the SDK web API exposes no redirect/timeout/size parameters, so those rely on the node's web module; (62) `gl.vm.get_timestamp()` is unsupported in Direct Mode and `warp()` does not move `gl.message.raw["datetime"]`, so time-dependent logic is tested with a fixture that moves both; (63) `run_nondet_unsafe` is a v0.2 name that does not exist in v0.4 (using it would not load).
