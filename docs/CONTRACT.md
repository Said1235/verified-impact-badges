# Contract overview — 3.0.0
**Flow:** `submit_claim` → publish marker in GitHub bio → `evaluate_claim` → IN_REVIEW (7 days, challengeable) → `finalize_claim` → APPROVED (soulbound record).

**States:** SUBMITTED, IN_REVIEW, CHALLENGED, NEEDS_MORE_EVIDENCE, APPROVED, REJECTED. The full 6×5 state/operation matrix is tested. No admin, transfer, revocation or upgrade.

**Consensus:** `gl.vm.run_nondet_default`. The validator re-reads GitHub, recomputes every field, re-runs the model and requires canonical equality; the agreed result is re-checked (`_check_eval`) before any write. Result fields: `schema_version, kind, claim_id, evidence_version, badge, criteria_version, sources[PRIMARY, CONTROL]{role,status,chars,commit}, control, criteria, decision, reasons`.

**Failures:** network, 403/408/429/5xx, unreadable API JSON → `[TRANSIENT]` (nothing written). Bad model output → `[LLM_ERROR]`. Failed ownership → `NEEDS_MORE_EVIDENCE`, never a rejection. REJECTED only when a criterion is CONTRADICTED or a challenge is substantiated.

**Challenges:** one open at a time, one per wallet per evidence version, no global cap, ≥48 h remain after a failed one; 7 days after filing, a dead URL no longer blocks (never approves or rejects by itself).

**Open design items:** evidence is not re-checked at finalization; no revocation; state changes apply at Accepted (wait for Finalized); an INDETERMINATE challenge keeps the claim CHALLENGED; commitments cover the first 6 000 characters plus total length.
