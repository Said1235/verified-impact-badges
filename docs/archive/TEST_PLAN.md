# Test plan and results

> **2.0.0:** proof of control and evidence ownership changed; `PROOF_OF_CONTROL.md` supersedes any statement here about `control_url`, page-text markers or signatures.

Environment: Python 3.12.3, genlayer-test 0.30.0, genlayer-py 0.19.2, genvm-linter 0.12.0rc1 (pre-release: the stable 0.11.0 does not load v0.4 runners), cloudpickle 3.1.3, pytest 9.2.0, GenVM bundle v0.6.0-rc14 (executor `v0.4.0-rc1-x86_64-linux-release`). `export GENVM_VERSION=v0.6.0-rc14` avoids the GitHub API rate limit.

| Layer | Command | Result (this environment) |
|---|---|---|
| Static | `genvm-lint check contracts/proof_of_impact_badges.py --json` | exit 0, `ok: true`, 15 methods (9 view / 6 write), 0 ctor params |
| Direct Mode | `python -m pytest tests/direct -q -p no:cacheprovider` | **384 passed**, 0 failed, 0 skipped (see TEST_RESULTS.txt) |
| Mutation | `python tools/mutation_runner.py contracts/proof_of_impact_badges.py tools/mutants_poi.py [from to]` | 104 mutants; see audit report §19 for which revision each was run on (not a full re-run on the final hash) |
| Real engine | `source .real-engine/env.sh; python tools/real_engine/services.py up --llm; python tools/real_engine/dump_schema.py contracts/proof_of_impact_badges.py; python tools/real_engine/poi_check.py contracts/proof_of_impact_badges.py` | 15/15 deterministic checks; 14/14 end-to-end on the http test build (5-line URL-scheme diff) |
| Studio integration | not run (no network access to Studionet from the build environment) | NOT EXECUTED |
| Fee profiling | not run | NOT EXECUTED |
| Real web+LLM end to end | attempted with the real web module, a local HTTPS server and a scripted LLM provider; the module never connected to the local server (cause not found), so `evaluate_claim` always ended `[TRANSIENT] SOURCE_UNREACHABLE` | superseded: run on the http test build, 14/14 |
| Property tests | seeded random fuzz of the URL canonicaliser (4 000 cases, idempotent) — Hypothesis was not used | partial |

Mutation survivors: #2, #3 (validator's own structural check of the leader result before the equality compare), #6 (validator checks its own result) — redundant with exact canonical equality, kept as defence in depth; #47 (JSON nesting counter) — a deeper structure is rejected anyway by the shape check; #51 (`@` in authority) — the label-character loop rejects `@` anyway. Mutants 0–46 were run against the contract one revision before the final one (the final revision only hardened the JSON nesting guard); the final contract passes the full suite and linter.

## Mandatory regression scenarios (A–R) → tests
A partial result: `test_validator_must_reproduce_source_independence`, `test_any_tampered_leader_result_is_never_accepted`, `test_validator_disagrees_on_every_decision_relevant_difference` · B thresholds: `test_near_duplicate_boundary`, `test_min_text_boundary`, community 1/2 (no scores exist) · C findings/recommendations: `test_stored_result_has_no_free_text_or_unverified_fields` · D ids: `test_claim_ids_are_exact_under_overlapping_submissions`, `test_failed_transaction_consumes_no_id…` · E stale: `test_stale_result_from_another_claim_or_version…`, `test_post_consensus_check_blocks_a_result_for_another_claim` · F: `test_failed_operation_with_a_previous_result_on_file…` · G commitments: `test_evidence_changed_after_review_requires_a_new_version`, `test_source_commitment_binds_length_and_prefix` · H: `test_hostile_300kb_html_is_bounded[*]`, `test_extract_scales_linearly` · I: `test_hostile_page_stays_data_inside_one_json_literal` · J: `test_min_text_boundary`, criteria tests · K: `test_mirrored_content_is_not_independent_corroboration[*]` · L: `test_all_transient_failures_revert_and_stay_retryable[18 cases]` · M: `test_third_party_declaring_the_dispute_resolved_changes_nothing` · N: `test_repeating_every_write_never_duplicates_or_corrupts` · O: `test_malformed_llm_output_is_rejected_safely[27 cases]` · P: `test_error_comparison_rules`, `test_leader_failure_is_never_agreed_with`, `test_both_nodes_hit_the_same_transient_failure`, `test_challenge_validator_never_agrees_with_a_failed_leader` · Q: `test_field_size_boundaries`, `test_pagination_and_missing_records` · R: `test_only_the_claimant_can_evaluate_or_update`, `test_public_surface_is_exactly_the_documented_one`, transition matrix.

## Not testable locally
Protocol appeals, undetermined consensus, leader rotation, multi-validator behaviour, real model behaviour, real fees, WASM timing of the largest inputs.
