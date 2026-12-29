# Security notes — contract 3.0.0
Source sha256 `70cd7939404d8e9392e38d81ca01c849b03d50244c62979b8de365e0075686a9`. Self-review only; no independent audit. **Not deployed.**

## Reviewer finding and what was wrong
> A claimant publishes their marker in a visitor-editable section of a profile owned by the claimed handle. Validators can agree on the marker and profile owner without proving who posted it, allowing someone else's work to earn a badge for the claimant's wallet. Accept the marker only from a platform-verified owner-editable field, not from arbitrary page text.

| Version | What it did | Why it failed |
|---|---|---|
| 1.0 | searched the marker in the text of a caller-chosen page | visitor comments prove "control" |
| 1.1 | also asked the model whether the page belonged to the handle | a model cannot know who wrote part of a page |
| 2.0 | marker in the GitHub bio **or** a `/.well-known` file on the claimant's domain | reproduced on the real executor: the web module follows redirects, so the claimant's own domain could redirect to another person's page and be approved |
| 3.0 | GitHub only; no caller-chosen URL or file | — |

## Rules in 3.0.0
- **Marker:** only a whole token of the `bio` field of `api.github.com/users/<handle>` (`type == "User"`, `login == handle`). The URL is derived by the contract.
- **Evidence:** only `https://github.com/<owner>/<repo>` or `.../pull/<n>`; everything judged by the model is read from the GitHub API and the raw README.
- **Pull request:** merged; opened by the handle; public base repository not owned by the handle; 1–50 commits and **every** commit attributed by GitHub to the handle.
- **Repository:** owned by the handle; not a fork; not private; **more than half** of the latest 30 commits attributed to the handle; LIVE_BUILDER also needs `has_pages`.
- A failed check never reaches the model. Every validator repeats all of it.
- There are no extra "corroboration" URLs, so third-party pages cannot contribute to an approval.

## What this does NOT prove (tell reviewers honestly)
1. **Originality.** Someone can copy another project's files into a new repository and commit them as their own. GitHub then attributes those commits to them. Only the challenge process (PLAGIARISM) and the model address this.
2. **Git authorship is set by the committer's e-mail.** A claimant can author commits of copied code under their own address.
3. **Second accounts / organisations:** a claimant can merge their own pull request into a repository owned by another account they control.
4. One GitHub account can be used with several wallets.
5. **Unauthenticated GitHub API rate limits** (HTTP 403, observed): treated as transient. A GitHub evaluation needs 3 API calls per node; how often validators hit the limit on Studionet is UNVERIFIED and may make evaluations fail repeatedly.
6. Challenge evidence is still a challenger-chosen public page; the node's web module protects against non-public addresses (verified for loopback); redirects are followed.
7. Studionet behaviour, fees and real model behaviour are UNVERIFIED.
