# Deployment (by the owner; nothing has been deployed)
Studionet, chain id 61999, `https://studio.genlayer.com/api`. Deploy the attached file; check `sha256sum` = `70cd7939404d8e9392e38d81ca01c849b03d50244c62979b8de365e0075686a9`; zero constructor arguments.
```
npm install -g genlayer@latest        # >= 0.40.0 (not installed or run here; check `genlayer <cmd> --help`)
genlayer network set studionet
FEES="$(genlayer estimate-fees --json 2>/dev/null)"
genlayer deploy --contract contracts/proof_of_impact_badges.py --fees "$FEES"
genlayer receipt <tx> --stdout --stderr     # check the execution result, not only the status
genlayer schema <address>                   # 15 methods, compare with contract_schema.json
```
**Test before resubmitting:** one repository claim and one pull-request claim with your own GitHub account (marker in the bio), then `evaluate_claim` with fees estimated by simulation. Watch for repeated `[TRANSIENT]` results: that is the GitHub rate limit.
