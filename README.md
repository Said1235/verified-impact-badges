# Verified Impact Badges

Web app for the deployed Proof-of-Impact Badges contract (`contracts/proof_of_impact_badges.py`) on GenLayer Studionet.

- Contract: [0x75cbEB61820B56A80C3b0790ADfCd9530D130a63](https://explorer-studio.genlayer.com/address/0x75cbEB61820B56A80C3b0790ADfCd9530D130a63)
- RPC `https://studio.genlayer.com/api`, chain id `61999`, SDK `genlayer-js` 2.0.0

## Run and deploy
`npm install`, `npm run dev`, `npm test`, `npm run build`. On Vercel, import the repository (Vite preset, output `dist`). Optional variable: `VITE_CONTRACT_ADDRESS`.

## How it works
At startup the app compares the live contract schema with `docs/contract_schema.json` and disables writes if they differ. Each transaction is tracked by its own hash. New claim ids come from `get_claim_id_by_request` with a unique nonce, never from claim lists.

## Release status: BLOCKED until verified
Not yet checked against the live network: schema and source match, wallet signing, fee estimates, and a full claim lifecycle. Injected (EIP-6963) wallets only; no WalletConnect. The GenLayer Transaction Kit is not used.

`docs/` holds the contract's original documents; where they say it is not deployed, they were written before this deployment.

---

## Proof-of-Impact Badges — GenLayer Intelligent Contract 3.0.0
Contract `contracts/proof_of_impact_badges.py` (1390 lines), sha256 `70cd7939404d8e9392e38d81ca01c849b03d50244c62979b8de365e0075686a9`. Deployed on Studionet at `0x75cbEB61820B56A80C3b0790ADfCd9530D130a63`; correspondence between the deployed code and this file is not yet verified.
Docs: `docs/SECURITY.md` (read first), `docs/CONTRACT.md`, `docs/FRONTEND_INTEGRATION_SPEC.md`, `docs/DEPLOYMENT.md`, `docs/contract_schema.json`, `docs/TEST_RESULTS.txt`.

## Verification
| Check | Result |
|---|---|
| `genvm-lint check` (0.12.0rc1) | ok |
| `python -m pytest tests/direct` | 279 passed |
| Real GenVM executor (rc14), production file | 15/15 deterministic checks |
| Real executor + web + LLM modules, scripted model, http test build (9 URL-scheme substitutions) | 13/13 |
| Mutation: ownership / authorship / proof (`tools/mutants_owner.py`) | 22/22 killed (3 needed new tests) |
| Full mutant list (`tools/mutants_poi.py`, 113) | only the first 11 run on 3.0.0: 8 killed, 3 redundant checks |
| Studionet, fees, real models | not run |

```
export GENVM_VERSION=v0.6.0-rc14
python -m pytest tests/direct -q -p no:cacheprovider
```
