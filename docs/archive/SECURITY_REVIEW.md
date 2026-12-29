# Security review (self-review; no independent audit has been performed)

> **2.0.0:** proof of control and evidence ownership changed; `PROOF_OF_CONTROL.md` supersedes any statement here about `control_url`, page-text markers or signatures.

**Superseded for v1.1.0 by `INTELLIGENT_CONTRACT_AUDIT_REPORT.md`** (findings A-01…A-13).

| # | Finding | Severity | Status |
|---|---|---|---|
| S1 | The request recommended `gl.vm.run_nondet_unsafe`; it does not exist in the pinned v0.4 SDK (`run_nondet` is the unsandboxed variant). | High (would not load / wrong sandboxing) | Fixed: `run_nondet_default` with custom comparators; guard test forbids both names. |
| S2 | `gl.vm.get_timestamp()` is unsupported in Direct Mode; `gl.message.datetime` does not exist; `warp()` does not move `gl.message.raw["datetime"]`. | Medium | Fixed: contract reads `gl.message.raw["datetime"]` (verified on the real engine: `submitted_at = 1795564800` for host time 2026-11-25T00:00:00Z); fixture moves it in tests. |
| S3 | LLM JSON nesting guard counted only `{`. Depth is bounded by the 1 500-char reply cap and Python 3.12 parsed 1 400 nested `[` fine, so no exploit was found. | Low | Hardened: counts `{` and `[`; `RecursionError` caught; tests added. |
| S4 | Mutation testing exposed seven test gaps (validator of challenges vs failed leader, post-consensus challenge check, structural checks only exercised via equality, 3xx label, same-host rule masked by duplicate detection, `>` inside comments). | Medium (test quality) | Fixed with new tests; mutants now die. |
| S5 | SSRF/redirect/DNS protection depends on the node's web module. Source of the rc14 module: `check_url` (ports 80/443, TLD allow-list, scheme list) and an SSRF-guarded resolver for non-allow-listed hosts; redirect behaviour not visible. The local end-to-end attempt did not succeed, so this is not proven. | High until verified on Studionet | **Open.** Do not call the contract production-safe against SSRF. |
| S6 | Content commitment covers a 6 000-char prefix + length; near-duplicate detection uses the same prefix. | Medium | Documented; tested; open by design. |
| S7 | A challenge the LLM keeps judging INDETERMINATE blocks finalisation indefinitely. (The cap-exhaustion and dead-URL flaws are fixed: see the audit report A-02, A-03.) | Medium | Open by design (safety over liveness); no bond designed. |
| S8 | A single transient failure on any source (including optional extras) reverts the whole evaluation. | Low | Documented trade-off (prevents node-divergent partial results). |
| S9 | `evaluate_claim` is claimant-only so third parties cannot burn the claimant's evidence versions; but `resolve_challenge`/`finalize_claim` are permissionless (deterministic, cannot change outcomes). | Info | By design. |
| S10 | Marker is public and derivable by anyone, but is claim-bound. | Info | By design. |

Critical/high items with no code fix: **S5**. No finding is marked closed without a code change plus a regression test (S1–S4).
