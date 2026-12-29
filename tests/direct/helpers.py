import json
import sys

BADGE = "LIVE_BUILDER"
OSS = "OPEN_SOURCE_CONTRIBUTOR"
REPO = "https://github.com/alice-dev/widget"
PR = "https://github.com/acme/widget/pull/7"
CH_URL = "https://evidence.example.org/report"
CRITERIA = {
    "LIVE_BUILDER": ["ATTRIBUTABLE_TO_CLAIMANT", "NOT_PARKED_OR_EMPTY", "REAL_IMPLEMENTATION", "SUBSTANTIVE_PRODUCT"],
    "OPEN_SOURCE_CONTRIBUTOR": ["ACCEPTED_OR_MERGED", "ATTRIBUTABLE_TO_CLAIMANT", "CONTRIBUTION_IDENTIFIABLE", "SUBSTANTIVE_CHANGE"],
    "TECHNICAL_AUTHOR": ["ATTRIBUTABLE_TO_CLAIMANT", "NOT_PROMOTIONAL", "ORIGINAL_AUTHORSHIP_EVIDENCE", "SUBSTANTIVE_TECHNICAL"],
    "SECURITY_RESEARCHER": ["ATTRIBUTABLE_TO_CLAIMANT", "DISCLOSURE_OR_PUBLICATION_EVIDENCE", "IDENTIFIABLE_FINDING",
                            "NO_SENSITIVE_EXPLOIT_DETAILS", "SUBSTANTIVE_REPORT"],
    "COMMUNITY_CREATOR": ["ACTIVITY_NOT_FOLLOWER_COUNT", "ATTRIBUTABLE_TO_CLAIMANT", "ORGANIZER_OR_EDUCATOR_ROLE",
                          "REPEATED_ACTIVITY", "SUBSTANTIVE_ACTIVITY"],
}


def module_of(contract=None):
    for name, mod in list(sys.modules.items()):
        if name.endswith("proof_of_impact_badges") and hasattr(mod, "_extract_text"):
            return mod
    raise RuntimeError("contract module not loaded")


def words(seed, n=90):
    return " ".join(f"{seed}w{i}" for i in range(n))


def html_page(seed, extra=""):
    return f"<html><body><p>{words(seed)}</p>{extra}</body></html>"


def crit_json(badge=BADGE, value="MET", **over):
    return json.dumps({"criteria": {**{c: value for c in CRITERIA[badge]}, **over}})


def addr(n):
    from genlayer.types import Address
    return Address(bytes([n]) * 20)


def mock(vm, regex, body, status=200):
    vm.mock_web(regex, {"method": "GET", "status": status, "body": body})


def commits(*authors):
    return [{"author": None if a is None else {"login": a}} for a in authors]


def github(vm, marker, handle="alice-dev", bio=None, user=None, repo=None, pr=None, repo_commits=None, pr_commits=None,
           readme=None, seed="alice", status=None):
    """The GitHub API + raw README as the contract sees them. `status` overrides one endpoint: user|pr|prcommits|repo|commits|readme."""
    st = status or {}
    j = json.dumps
    mock(vm, r"^https://api\.github\.com/users/", j({"login": handle, "type": "User", "bio": ("dev " + marker) if bio is None else bio,
                                                   **(user or {})}), st.get("user", 200))
    mock(vm, r"/repos/[^/]+/[^/]+/pulls/\d+/commits", j(commits(handle, handle) if pr_commits is None else pr_commits), st.get("prcommits", 200))
    mock(vm, r"/repos/[^/]+/[^/]+/pulls/\d+$", j({"merged": True, "commits": 2, "title": "Add streaming parser", "body": words("pr", 40),
                                                  "user": {"login": handle}, "additions": 420, "deletions": 12, "changed_files": 9,
                                                  "base": {"repo": {"full_name": "acme/widget", "private": False, "owner": {"login": "acme"}}},
                                                  **(pr or {})}), st.get("pr", 200))
    mock(vm, r"/repos/[^/]+/[^/]+/commits", j(commits(*[handle] * 5) if repo_commits is None else repo_commits), st.get("commits", 200))
    mock(vm, r"^https://api\.github\.com/repos/[^/]+/[^/]+$", j({"fork": False, "private": False, "has_pages": True, "owner": {"login": handle},
                                                                "description": "parser", **(repo or {})}), st.get("repo", 200))
    mock(vm, r"^https://raw\.githubusercontent\.com/", "# widget\n" + words(seed) if readme is None else readme, st.get("readme", 200))


def world(vm, marker, badge=BADGE, llm=None, **kw):
    vm.clear_mocks()
    github(vm, marker, **kw)
    vm.mock_llm(r"POI-EVAL v1", llm if llm is not None else crit_json(badge))


def submit(vm, poi, who, badge=BADGE, primary=None, handle="alice-dev", nonce="n1"):
    if primary is None:
        primary = PR if badge == OSS else f"https://github.com/{handle}/widget"
    with vm.prank(who):
        return poi.submit_claim(badge, primary, handle, nonce)


def do_eval(vm, poi, who, cid, **kw):
    c = poi.get_claim(cid)
    world(vm, poi.get_marker(cid), badge=c["badge"], handle=c["handle"], **kw)
    with vm.prank(who):
        return poi.evaluate_claim(cid)


def in_review(vm, poi, who, **kw):
    cid = submit(vm, poi, who, **kw)
    assert do_eval(vm, poi, who, cid) == "IN_REVIEW"
    return cid


def challenge_world(vm, outcome="NOT_SUBSTANTIATED", ch_body=None, ch_status=200, raw_llm=None, **kw):
    vm.clear_mocks()
    github(vm, "unused", **kw)
    mock(vm, r"^https://evidence\.example\.org/", html_page("evid") if ch_body is None else ch_body, ch_status)
    vm.mock_llm(r"POI-CHALLENGE v1", raw_llm if raw_llm is not None else json.dumps({"outcome": outcome}))


def challenge(vm, poi, who, cid, reason="FAKE_EVIDENCE", url=CH_URL):
    with vm.prank(who):
        return poi.challenge_claim(cid, reason, url)


def resolve(vm, poi, cid, **kw):
    challenge_world(vm, **kw)
    return poi.resolve_challenge(cid)


def spy_prompts(monkeypatch):
    import genlayer.nondet as nd
    seen, orig = [], nd.exec_prompt
    monkeypatch.setattr(nd, "exec_prompt", lambda prompt, **kw: (seen.append(prompt), orig(prompt, **kw))[1])
    return seen


def result_of(poi, cid):
    return json.loads(poi.get_claim(cid)["result_json"])
