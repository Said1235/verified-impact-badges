# Evidence model

> **2.0.0:** proof of control and evidence ownership changed; `PROOF_OF_CONTROL.md` supersedes any statement here about `control_url`, page-text markers or signatures.

## URL policy (`_canon_url`, no regular expressions; fuzzed, idempotent)
HTTPS only; ASCII printable, no whitespace/control/backslash; ≤ 512 chars; no credentials; port absent or 443; fragment dropped; host lower-cased, labels `[a-z0-9-]`, ≥ 2 labels, alphabetic TLD (rejects IPv4/numeric/hex hosts), no IPv6 literals, no `localhost` or `.local/.localhost/.internal/.lan/.home.arpa/.corp/.intranet/.private`; percent-escapes normalised (unreserved decoded, others upper-cased, `%00–%1F/%7F` rejected, `%2F` kept encoded); dot segments resolved; duplicate slashes and trailing slash removed; query params sorted. Query strings are semantic and kept, so a claimant can vary tracking parameters (limitation).

## Retrieval (`_fetch`, only inside the non-deterministic block)
`gl.nondet.web.get(url)`: status → transient (408/429/5xx/network error) or source status; body ≤ 400 000 bytes (checked after receipt); content type must be text-like; bounded single-pass HTML→text (`bytes.find`-based, O(n): comments, `<script>`, `<style>`, tags dropped; unclosed constructs discard the rest; ASCII lower-casing keeps indices aligned; invalid UTF-8 replaced). 300 KB hostile documents (deep nesting, huge/unclosed attributes, comment/script floods, lookalike closers, entity floods, Unicode) are tested for < 1.5 s native and linear scaling. Unicode normalisation (NFKC) is not applied.

## Commitments
`commit = Keccak256(enc("POI-SRC-v1", len(text), text[:6000]))` for OK sources. It binds the first 6 000 normalised characters and the total length. A same-length edit beyond the prefix is not detected (documented, tested). The claim stores the PRIMARY commit; challenge resolution recomputes it (`primary_unchanged`).

## Proof of control
Marker `poi1-` + first 32 hex of Keccak256(enc(contract address, chain id, claim id, claimant, criteria version, badge)). The marker is public (`get_marker`) and claim-bound; another claimant's marker does not satisfy a different claim. It proves control of a public location at observation time only.

## Independence
Primary counts 1. An extra source counts only if its status is OK, its host differs from every counted host, and its token set is < 80 % Jaccard-similar to every counted text. The control page never counts. Mirrors, whitespace/markup variants and syndicated copies with small additions are not counted; a near-duplicate with > 20 % added text, or a source that merely cites the original, can still count.

## Relevance
Deterministic gates (status OK, ≥ 200 chars, marker, enough independent sources) run before any LLM call. Relevance to the badge is judged only by the closed rubric; a keyword-only page can be judged NOT_MET but the LLM is not infallible.

## Privacy
Only URLs, a handle, commitments and the structured result are stored; no page content. `NO_SENSITIVE_EXPLOIT_DETAILS` is a rubric criterion for security reports, but the contract cannot stop a claimant from submitting a URL that itself exposes sensitive material.
