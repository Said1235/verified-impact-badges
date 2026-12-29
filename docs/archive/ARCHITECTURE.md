# Architecture

> **2.0.0:** proof of control and evidence ownership changed; `PROOF_OF_CONTROL.md` supersedes any statement here about `control_url`, page-text markers or signatures.

Single contract `ProofOfImpactBadges` (header `# v0.4.0`, runner `py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0`).

## Deterministic part (contract code, storage, state machine)
URL validation/canonicalisation, ID allocation, idempotency/uniqueness indexes, authorisation, deadlines (`gl.message.raw["datetime"]`, the transaction time — never a caller clock), state transitions, decision derivation, credential issuance, views.

## Non-deterministic part (only `_fetch` and `_ask` call `gl.nondet.*`)
`_run_evaluation` / `_run_challenge` run inside `gl.vm.run_nondet_default(leader_fn, validator_fn, compare_user_errors=…, compare_vm_errors=…)`. They receive a plain-data snapshot (no `self`, no storage proxies) and perform: bounded HTTP fetch → bounded HTML→text → commitments → marker check → source independence → LLM call(s). Nothing is written inside. After consensus the contract re-validates the agreed result (`_check_eval` / `_check_challenge`) and only then writes.

## Storage (`gl.storage.TreeMap` with fully typed keys/values, `@gl.storage.allow` dataclasses)
`claims[u256]`, `request_index[str]`, `active_index[str]`, `claimant_count[Address]`, `claimant_items["<addr>:<seq10>"]`, `versions["<claim>:<v>"]`, `challenges["<claim>:<i>"]`, `challenger_index["<claim>:<addr>"]`, `credentials[u256]`. Extra URLs are stored as one `"\n"`-joined string. No unbounded iteration anywhere; the only loop over records is the paginated claimant list (≤ 50).

## Public API
Writes: `submit_claim(badge, primary_url, control_url, extra_urls, handle, nonce) -> int`, `update_evidence(claim_id, primary_url, control_url, extra_urls) -> int`, `evaluate_claim(claim_id) -> str`, `challenge_claim(claim_id, reason, evidence_url) -> int`, `resolve_challenge(claim_id) -> str`, `finalize_claim(claim_id)`.
Views: `get_claim`, `get_marker`, `get_claim_id_by_request`, `list_claims_by_claimant`, `get_challenge`, `get_evidence_version`, `get_credential`, `get_catalog`, `get_limits`.
No payable methods, no `__receive__`, no admin/owner, no transfer/approve, no upgrade.

## Why the caller cannot steer the evaluation
Prompts are built in contract code from constants. The caller supplies only badge, URLs, a ≤64-char handle and a ≤32-char nonce. Page text is embedded as a single JSON string literal between boundary lines whose tag is the Keccak256 of the text itself (an attacker cannot pre-compute a closing line).

## Constants (single section of the source)
See `get_limits()` / the CONSTANTS section: review window 604 800 s, challenge grace 604 800 s, post-challenge extension 172 800 s, 5 evidence versions, 2 extra URLs, page size 50, URL 512, handle 64, nonce 32, body 400 000 B, min text 200, source text 6 000, LLM reply 1 500, near-duplicate 80 %.
