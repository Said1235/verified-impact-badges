# Deployment (to be run by the contract owner — nothing was deployed from this environment)

> **2.0.0:** proof of control and evidence ownership changed; `PROOF_OF_CONTROL.md` supersedes any statement here about `control_url`, page-text markers or signatures.

Target: **Studionet**, chain id 61999, RPC `https://studio.genlayer.com/api`, explorer `https://explorer-studio.genlayer.com`. Do not use Studio Next (61997) or Bradbury (4221). Re-check the network values in the wallet immediately before deploying: a matching chain id or an "already added" message does not prove the RPC/explorer are the official ones.

## Gates (all must hold)
1. The first two lines of the file are `# v0.4.0` and `# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }`, followed by a blank line (`tests/direct/test_source_guards.py`).
2. `sha256sum contracts/proof_of_impact_badges.py` equals the value in `RELEASE_MANIFEST.md`.
3. Deploy the attached **file**, not text pasted from a chat.
4. Verify the runner hash is still the one announced for Studio (it is not an eternal constant).

## Optional pre-check without a transaction
`gen_getContractSchemaForCode` loads the contract in that network's GenVM (does not run `__init__`):
`curl -s https://studio.genlayer.com/api -H 'content-type: application/json' -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"gen_getContractSchemaForCode\",\"params\":[\"0x$(xxd -p contracts/proof_of_impact_badges.py | tr -d '\n')\"]}"`
A `result` with 15 methods is expected; an `execution failed` error carries the real cause.

## Deploy with the official CLI (genlayer ≥ 0.40.0; NOT installed or run here — check `genlayer <command> --help`)
```
npm install -g genlayer@latest             # must be >= 0.40.0
genlayer network set studionet
genlayer account create --name poi         # or use your existing account
FEES="$(genlayer estimate-fees --json 2>/dev/null)"; echo "$FEES"     # must be JSON, otherwise FeesDistributionMissing
genlayer deploy --contract contracts/proof_of_impact_badges.py --fees "$FEES"       # zero constructor arguments
```
Every write after deployment also needs fees. For writes that call the LLM estimate by simulation: `genlayer estimate-fees <address> evaluate_claim --args <claim_id> --json`.

## Verify (accepted/finalized is not the same as executed correctly)
```
genlayer receipt <txHash> --stdout --stderr     # execution result must be success
genlayer schema <address>                       # 15 methods: submit_claim … get_limits
genlayer call <address> get_catalog             # 5 badges, criteria_version "1"
genlayer call <address> get_limits              # total_claims 0, review_window_seconds 604800
```
Then compare: contract source sha256 and `genlayer schema` output against the manifest. Stop if they differ. Record tx hash, address, explorer link, timestamp.

## First functional test on Studionet (recommended before relying on it)
1. `submit_claim` with a page on your domain or a GitHub PR/repo; 2. `get_claim <id>`; publish `marker` in the `proof_url` file or your GitHub bio; 3. `evaluate_claim <id>` from the same wallet; 4. check status **and** execution result and `get_claim`.
Expected unknowns: real fee estimates, real validator/LLM agreement rate, whether the node's web module follows redirects and enforces your target hosts.
