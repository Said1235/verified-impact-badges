# Release manifest

| Item | Value |
|---|---|
| Contract file | `contracts/proof_of_impact_badges.py` (1 318 lines, 55 772 bytes) |
| sha256 | `1363c8a82c7e349da9c3c3cd2f53fc35854815e2f2c4c52bc08175eb47562709` |
| Dependency header | `# v0.4.0` / `# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }` |
| Contract / criteria / schema versions | 1.1.0 / "1" / 1 |
| Runner (verified present in bundle v0.6.0-rc14) | `py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0` |
| Executor used for the real-engine run | `v0.4.0-rc1-x86_64-linux-release` (bundle `v0.6.0-rc14`) |
| SDK / tools | genlayer-test 0.30.0, genlayer-py 0.19.2, genvm-linter 0.12.0rc1 (pre-release, required: stable 0.11.0 cannot load v0.4), cloudpickle 3.1.3, pytest 9.2.0, Python 3.12.3 |
| Network | Studionet, chain id 61999 (intended); **not deployed** |
| Deployment address / tx hash / receipt | **none — not deployed** |
| ABI / schema | 15 methods (`genvm-lint` and real `#get-schema`) |
| Build / test commands | see TEST_PLAN.md |
| Results | lint ok; 384 passed; mutation: see audit report §19; real engine 15/15 + 14/14 (http test build) |
| Not executed | Studio integration, fee profiling, real models, independent audit |
| Release recommendation | **BLOCKED** (see the audit report). Suitable for a controlled Studionet trial by the owner. |
