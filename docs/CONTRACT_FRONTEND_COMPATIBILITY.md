# Contract and frontend compatibility

Address `0x75cbEB61820B56A80C3b0790ADfCd9530D130a63`. The Studio explorer (read 2026-12-29) shows deploy tx `0x45d725b5...0e4a1238`, FINALIZED, SUCCESS.
The deployed code and schema have **not** been compared with this repository. The table comes from `docs/contract_schema.json`; the app compares method names, parameter types and read/write flags at startup.

| Method | Type | Parameters | Returns | Used | Permission and transition |
|---|---|---|---|---|---|
| `challenge_claim` | write | claim_id, reason, evidence_url | int | yes | Not claimant; IN_REVIEW before deadline, to CHALLENGED |
| `evaluate_claim` | write | claim_id | string | yes | Claimant; SUBMITTED to IN_REVIEW, NEEDS_MORE_EVIDENCE or REJECTED |
| `finalize_claim` | write | claim_id | null | yes | Anyone; IN_REVIEW after deadline, to APPROVED |
| `get_catalog` | read | none | dict | yes | Public view |
| `get_challenge` | read | claim_id, index | dict | yes | Public view |
| `get_claim` | read | claim_id | dict | yes | Public view |
| `get_claim_id_by_request` | read | claimant, badge, primary_url, nonce | int | yes | Public view |
| `get_credential` | read | claim_id | dict | yes | Public view |
| `get_evidence_version` | read | claim_id, version | dict | no | Public view |
| `get_limits` | read | none | dict | yes | Public view |
| `get_marker` | read | claim_id | string | no | Public view |
| `list_claims_by_claimant` | read | claimant, offset, limit | array | yes | Public view |
| `resolve_challenge` | write | claim_id | string | yes | Anyone; CHALLENGED to IN_REVIEW, REJECTED or NEEDS_MORE_EVIDENCE |
| `submit_claim` | write | badge, primary_url, handle, nonce | int | yes | Anyone; creates SUBMITTED |
| `update_evidence` | write | claim_id, primary_url | int | yes | Claimant; SUBMITTED or NEEDS_MORE_EVIDENCE |

Errors use the prefixes `[EXPECTED]`, `[TRANSIENT]` and `[LLM_ERROR]`; see `FRONTEND_INTEGRATION_SPEC.md`.

## SDK decision (reviewed 2026-12-22)
The [Transaction Kit guide](https://docs.genlayer.com/developers/decentralized-applications/transaction-kit-integration) installs it from GitHub; its core package depends on the `genlayer-js` `v2-dev` branch. It is not used, to avoid mixing with stable 2.0.0. Fees are estimated with `estimateTransactionFeesForWrite`.
