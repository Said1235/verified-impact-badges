# Discovery report (Phase 1)

> **2.0.0:** proof of control and evidence ownership changed; `PROOF_OF_CONTROL.md` supersedes any statement here about `control_url`, page-text markers or signatures.

Sources actually read: the starter kit and operational guide supplied by the owner; the official skills repo `genlayerlabs/skills` (HEAD `0ff254f`, 2026-11-26, plugin `genlayer-dev` 1.2.0); the official boilerplate (HEAD `e685f1f`, 2026-06-10 — still v0.2, runner `1jb45aa8…`, not used); the pinned runner `py-genlayer:kz…` and its std-lib package extracted from the GenVM bundle `v0.6.0-rc14` (SDK source); the Equivalence Principle docs page (retrieved copy of 2026-12-16 still uses v0.2 naming). `sdk.genlayer.com/.../api.txt` and the v0.4 migration guide returned a client error when fetched, so the SDK source was read directly (higher authority per the guide's own hierarchy).

Contradictions found and how they were resolved (details in SECURITY_REVIEW.md): `run_nondet_unsafe` (v0.2) vs `run_nondet` (v0.4 unsandboxed) vs `run_nondet_default`; the supplied skills text claiming Studionet is gasless (v0.2 era) vs the 23-nov announcement and the current CLI skill (fees required); `gl.message.datetime` (absent) vs `gl.message.raw["datetime"]` (present); `gl.vm.get_timestamp()` unsupported in Direct Mode.

Verified in the SDK source: `Keccak256`, `gl.message.{sender_address, contract_address, chain_id, raw}`, `gl.nondet.web.{get, request, render}` (no redirect/timeout/size parameters), `gl.nondet.exec_prompt`, `gl.nondet.NondetException`, `gl.vm.{run_nondet, run_nondet_default, Return, UserError}`, `gl.storage.{allow, TreeMap}`, `@gl.public.{view, write}`.

Compatibility: see RELEASE_MANIFEST.md. Not verified: genlayer CLI 0.40.0 (not installed), the live Studionet RPC (not reachable from the build environment).
