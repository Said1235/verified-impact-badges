# Contract and frontend compatibility

Address `0xcB1fD7d43dFf211Ef144ECC9997a3A47317a443e`. The Studio explorer (read 2026-12-22) shows deploy tx `0x2a0774eb...d5c4690f`, FINALIZED, SUCCESS.
The deployed code and schema have **not** been compared with this repository. The table comes from `docs/contract_schema.json`; the app compares method names, parameter types and read/write flags at startup.

| Method | Type | Parameters | Returns | Used | Permission and transition |
|---|---|---|---|---|---|
| `challenge_claim` | write | claim_id: "int", reason: "string", evidence_url: "string" | int | yes | Not claimant; IN_REVIEW before deadline, to CHALLENGED |
| `evaluate_claim` | write | claim_id: "int" | string | yes | Claimant; SUBMITTED to IN_REVIEW, NEEDS_MORE_EVIDENCE or REJECTED |
| `finalize_claim` | write | claim_id: "int" | null | yes | Anyone; IN_REVIEW after deadline, to APPROVED |
| `get_catalog` | read | none | dict | yes | Public view |
| `get_challenge` | read | claim_id: "int", index: "int" | dict | yes | Public view |
| `get_claim` | read | claim_id: "int" | dict | yes | Public view |
| `get_claim_id_by_request` | read | claimant: "string", badge: "string", primary_url: "string", nonce: "string" | int | yes | Public view |
| `get_credential` | read | claim_id: "int" | dict | yes | Public view |
| `get_evidence_version` | read | claim_id: "int", version: "int" | dict | no | Public view |
| `get_limits` | read | none | dict | yes | Public view |
| `get_marker` | read | claim_id: "int" | string | no | Public view |
| `list_claims_by_claimant` | read | claimant: "string", offset: "int", limit: "int" | array | yes | Public view |
| `resolve_challenge` | write | claim_id: "int" | string | yes | Anyone; CHALLENGED to IN_REVIEW, REJECTED or NEEDS_MORE_EVIDENCE |
| `submit_claim` | write | badge: "string", primary_url: "string", control_url: "string", extra_urls: [{"$rep": "string"}], handle: "string", nonce: "string" | int | yes | Anyone; creates SUBMITTED |
| `update_evidence` | write | claim_id: "int", primary_url: "string", control_url: "string", extra_urls: [{"$rep": "string"}] | int | yes | Claimant; SUBMITTED or NEEDS_MORE_EVIDENCE |

Errors use the prefixes `[EXPECTED]`, `[TRANSIENT]` and `[LLM_ERROR]`; see `FRONTEND_INTEGRATION_SPEC.md`.

## SDK decision (reviewed 2026-12-22)
The [Transaction Kit guide](https://docs.genlayer.com/developers/decentralized-applications/transaction-kit-integration) installs it from GitHub; its core package depends on the `genlayer-js` `v2-dev` branch. It is not used, to avoid mixing with stable 2.0.0. Fees are estimated with `estimateTransactionFeesForWrite`.
