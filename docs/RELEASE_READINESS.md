# Release readiness (2026-12-22): BLOCKED

| Requirement | Status | Evidence or reason |
|---|---|---|
| Contract source hash matches audit | PASS | `sha256sum` |
| Build, type check, 5 unit tests | PASS | `npm run verify:release` |
| Layout without overflow or console errors | PASS (mocked data) | `python3 test/visual.py` |
| Deployment exists | PASS | Studio explorer, FINALIZED / SUCCESS |
| Deployed code and schema match the repository | UNVERIFIED | Studio RPC not reachable from the build environment |
| Live reads, wallet signing, fees, lifecycle | UNVERIFIED | Same |
| Transaction Kit | Not used | Depends on the `genlayer-js` `v2-dev` branch |
| WalletConnect | Not implemented | Needs a project ID |
| Integration, concurrency and wallet browser tests | Not done | Only unit tests with fake I/O |
| Independent review, Claude Code hook, project skill, CLAUDE.md, other requested docs | Not done | |
