# Verified Impact Badges

Web app for the deployed Proof-of-Impact Badges contract (`contracts/proof_of_impact_badges.py`) on GenLayer Studionet.

- Contract: [0xcB1fD7d43dFf211Ef144ECC9997a3A47317a443e](https://explorer-studio.genlayer.com/address/0xcB1fD7d43dFf211Ef144ECC9997a3A47317a443e)
- RPC `https://studio.genlayer.com/api`, chain id `61999`, SDK `genlayer-js` 2.0.0

## Run and deploy
`npm install`, `npm run dev`, `npm test`, `npm run build`. On Vercel, import the repository (Vite preset, output `dist`). Optional variable: `VITE_CONTRACT_ADDRESS`.

## How it works
At startup the app compares the live contract schema with `docs/contract_schema.json` and disables writes if they differ. Each transaction is tracked by its own hash. New claim ids come from `get_claim_id_by_request` with a unique nonce, never from claim lists.

## Release status: BLOCKED until verified
Not yet checked against the live network: schema and source match, wallet signing, fee estimates, and a full claim lifecycle. Injected (EIP-6963) wallets only; no WalletConnect. The GenLayer Transaction Kit is not used.

`docs/` holds the contract's original documents; statements there that it is not deployed predate this deployment.

---

# Contract
# Proof-of-Impact Badges — GenLayer Intelligent Contract (GenVM v0.4)

Contract: `contracts/proof_of_impact_badges.py` (zero-argument constructor). Docs: `docs/`. Start with `docs/RELEASE_MANIFEST.md` and `docs/DEPLOYMENT.md`.

```
pip install -r requirements.txt && pip install --pre genvm-linter
export GENVM_VERSION=v0.6.0-rc14
genvm-lint check contracts/proof_of_impact_badges.py --json
python -m pytest tests/direct -q -p no:cacheprovider                      # 384 tests
python tools/mutation_runner.py contracts/proof_of_impact_badges.py tools/mutants_poi.py
bash tools/real_engine/setup_real_engine.sh v0.6.0-rc14                   # ~0.5 GB, needs git, curl, root
source .real-engine/env.sh && python tools/real_engine/services.py up --llm
python tools/real_engine/dump_schema.py contracts/proof_of_impact_badges.py
python tools/real_engine/poi_check.py contracts/proof_of_impact_badges.py
```
Status: deployed on Studionet at the address above; correspondence with this source is not yet verified. See `docs/SECURITY_REVIEW.md` and `docs/INTELLIGENT_CONTRACT_AUDIT_REPORT.md` before relying on it.

Frontend designer: start with `docs/FRONTEND_INTEGRATION_SPEC.md` and `docs/contract_schema.json`.
