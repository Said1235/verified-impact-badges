# Consensus design

> **2.0.0:** proof of control and evidence ownership changed; `PROOF_OF_CONTROL.md` supersedes any statement here about `control_url`, page-text markers or signatures.

## API choice (verified in the pinned SDK source)
In the v0.4 SDK (`py-lib-genlayer-std`, runner `kz…`): `gl.vm.run_nondet_unsafe` **does not exist**. `gl.vm.run_nondet` is the *unsandboxed* variant and `gl.vm.run_nondet_default` is the sandboxed one (v0.2 names were the opposite). We use `run_nondet_default` with custom error comparators and implement the full field-by-field comparison inside the validator function. `gl.eq_principle.strict_eq`, `prompt_comparative` and `prompt_non_comparative` are not used.

## Leader result (closed schema, `schema_version = 1`) — evaluation
`schema_version, kind="EVALUATION", claim_id, evidence_version, badge, criteria_version, sources[{role,status,chars,commit}], control (PROVEN|NOT_FOUND), independent_sources, criteria [[id,value]…] sorted by id, decision (SUPPORTED|NOT_SUPPORTED|INCONCLUSIVE), reasons [codes]`.
No scores, no prose, no free-text findings or recommendations: those fields do not exist, so they cannot be stored unchecked. `criteria` is present only when all gates pass (primary OK, control PROVEN, enough independent sources); otherwise it is `[]`.
Challenge result: `schema_version, kind="CHALLENGE", claim_id, challenge_index, evidence_version, reason, sources[PRIMARY, CHALLENGE], primary_unchanged, outcome (SUBSTANTIATED|NOT_SUBSTANTIATED|INDETERMINATE|EVIDENCE_CHANGED)`.

## What is computed by whom
| Field | Computed by | Verified by validator |
|---|---|---|
| source status, chars, commitment | contract code from the fetched bytes | re-fetch and recompute, exact equality |
| control | contract: marker substring in normalised text | recompute |
| independent_sources | contract: host ≠, near-duplicate (≥ 80 % token-set Jaccard) rejected | recompute |
| criteria values | LLM (closed enum) | validator's own LLM run, exact equality |
| decision, reasons | contract (`_derive`) from the fields above | re-derived in `_check_eval` AND compared |

## Validator procedure (`_validate_evaluation`)
1. If the leader result is not `gl.vm.Return`: re-run the evaluation; if it raises, the framework compares the errors; if it succeeds, raise `[LLM_ERROR] LEADER_FAILED_VALIDATOR_OK` (never agree).
2. `_check_eval(leader, snapshot)`: closed keys, types (bool is not int), enums, bounds, roles/ordering, commit format, claim id / evidence version / badge / criteria version equal to the snapshot, cross-field consistency, decision and reasons equal to `_derive(...)`.
3. Independently re-run `_run_evaluation(snapshot)`; any `UserError` → disagree.
4. Canonicalise both (`json.dumps(sort_keys, compact)`) and require byte equality. A missing field is never equivalent to a present one.
After consensus the contract runs `_check_eval` again on the agreed result before any write (`RESULT_INVALID` otherwise).

## Error classification
| Situation | Handling |
|---|---|
| business rule violation | `[EXPECTED] CODE`; agree only if identical |
| network error, 408, 429, 5xx | `[TRANSIENT]`; leader and validator both transient ⇒ agree ⇒ transaction fails, **state unchanged, retryable** |
| 3xx / 4xx / too large / too short / wrong content type | recorded as source status ⇒ `INCONCLUSIVE` (never a rejection) |
| LLM unavailable / malformed / duplicate keys / bad enum / extra key / oversized | `[LLM_ERROR]`; never agrees; nothing stored |
| VM errors | never agree |
| unknown errors | never agree |
| undetermined consensus / protocol appeal | cannot occur in contract code; see KNOWN_LIMITATIONS |
Rule: temporary unavailability never produces a permanent decision.

## Disagreement conditions (all tested)
Any different source status/commit/char count, marker result, independent count, criterion value, decision or reason; extra or missing key; wrong type; result bound to another claim or evidence version; leader failure with validator success; LLM output failure on either side.

## Known consequence of strict equality
Dynamic pages or two LLM runs that differ on a criterion cause disagreement (liveness cost). We do not relax equivalence; the rubric is enumerated and boundary-oriented instead.
