# Known limitations

> **2.0.0:** proof of control and evidence ownership changed; `PROOF_OF_CONTROL.md` supersedes any statement here about `control_url`, page-text markers or signatures.

1. Not deployed, not tested on Studionet, no fee profile. Real validator/LLM agreement rates are unknown.
2. SSRF, redirect, DNS-rebinding and response-size behaviour depend on the node web module (source reviewed for rc14; not verified end to end).
3. No identity: a marker proves control of a public location at observation time; wallets are free (Sybil).
4. Evidence commitments cover the first 6 000 normalised characters + total length; near-duplicate detection uses the same prefix; query-string variants are distinct URLs; no Unicode normalisation.
5. Independence is structural (host + content similarity). A source that merely cites another, or a copy with >20 % added text, can still count.
6. LLM judgement is the only relevance/attribution/plagiarism check; prompt-injection resistance of real models is unverified.
7. Strict validator equality can cause disagreement on dynamic pages or borderline criteria.
8. A challenge that stays INDETERMINATE (or a persistently failing model) blocks the claim; there is no bond (no economic design was made). Paid sybil challenges can delay approval. Evidence is not re-checked at finalisation.
9. No revocation, no upgrade, no admin, no ERC-721/ERC-5192 layer (by design).
10. Protocol appeals, undetermined consensus and leader rotation are outside contract visibility and Direct Mode.
11. Thresholds (200 chars, 80 %, 7 days, 2 sources for COMMUNITY_CREATOR) are justified heuristics, not measurements.
12. The commit hash of a source repository is not recorded (the work directory is not a git repository); the file sha256 is the integrity anchor.
