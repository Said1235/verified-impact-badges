# Proof of control and ownership (contract 2.0.0)

## The reviewer finding
> A claimant publishes their marker in a visitor-editable section of a profile owned by the claimed handle. Validators can agree on the marker and profile owner without proving who posted it, allowing someone else's work to earn a badge for the claimant's wallet.

Correct, and it applied to 1.0.0 and 1.1.0: the marker was searched in the flattened text of a caller-chosen page. The 1.1.0 mitigation (asking the model whether the page belongs to the handle) did not fix it: the model cannot know who wrote a section of a page.

## Rule now
Page text is never proof of anything. The contract derives the proof location itself (`proof_url`); the caller cannot choose it.

| Evidence | Marker accepted only from | Ownership of the evidence, checked by code |
|---|---|---|
| `DOMAIN_PAGE` (any https page not on github.com) | a whole line of `https://<same host>/.well-known/poi-badge.txt`; must not be HTML; `text/plain` if a content type is sent; ≤ 4 096 B | the proof file is on the evidence's own host |
| `GITHUB_PULL_REQUEST` | the account's **bio** from `api.github.com/users/<handle>` (`type == "User"`, login = handle) | `merged == true`, `user.login == handle`, public base repository not owned by the handle |
| `GITHUB_REPO` | same bio | `owner.login == handle`, not a fork, not private |

Allowed: LIVE_BUILDER → domain; OPEN_SOURCE_CONTRIBUTOR → pull request; TECHNICAL_AUTHOR, SECURITY_RESEARCHER, COMMUNITY_CREATOR → domain or own repository. A failed ownership check never reaches the model.

## Residual limits (not solved by this change)
1. Control of a domain or account is not originality: someone can copy another person's work onto their own site. Only the challenge process and the model address that.
2. A claimant with a second account or an organisation can merge their own pull request into a repository they do not own by login; substance is then judged only by the model.
3. The same GitHub account or domain can be used with several wallets (their own evidence, several badges).
4. Unauthenticated GitHub API requests are rate-limited per IP (observed: HTTP 403). The contract treats it as transient; how often validators hit it on Studionet is UNVERIFIED and could make GitHub evaluations fail repeatedly.
5. Redirect behaviour of the node's web module is UNVERIFIED. If it follows redirects, a site that itself redirects its `/.well-known/` path to attacker-controlled content would defeat the domain proof.
6. Not supported: Medium, X, dev.to and other platforms (no verified owner-only field implemented), GitHub security advisories.
