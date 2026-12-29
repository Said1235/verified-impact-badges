# Release readiness (2026-12-29): BLOCKED

| Requirement | Status | Evidence or reason |
|---|---|---|
| Contract source matches GitHub main (3.0.0, sha256 `70cd7939…`) | PASS | `sha256sum` |
| Build, type check, 5 unit tests | PASS | `npm run verify:release` |
| Contract tests, 279 (local simulator) | PASS | `pytest tests/direct` |
| Layout without overflow or console errors | PASS (mocked data) | `python3 test/visual.py` |
| Deployment `0x75cb…0a63` exists | PASS | Studio explorer, FINALIZED / SUCCESS |
| Deployed code and schema match the repository | UNVERIFIED | Studio RPC not reachable from the build environment |
| Live reads, wallet signing, fees, lifecycle | UNVERIFIED | Same |
| Transaction Kit | Not used | Depends on the `genlayer-js` `v2-dev` branch |
| WalletConnect | Not implemented | Needs a project ID |
| Integration, concurrency and wallet browser tests | Not done | Only unit tests with fake I/O |
| Independent review, Claude Code hook, project skill, CLAUDE.md, other requested docs | Not done | |
