import json
import sys

BADGE = "LIVE_BUILDER"
P_URL = "https://app.example.com/"
C_URL = "https://gist.example.org/alice/proof"
X1_URL = "https://news.example.net/review-of-app"
X2_URL = "https://blog.example.io/another-review"

CRITERIA = {
    "LIVE_BUILDER": ["ATTRIBUTABLE_TO_CLAIMANT", "NOT_PARKED_OR_EMPTY", "REAL_IMPLEMENTATION", "SUBSTANTIVE_PRODUCT"],
    "OPEN_SOURCE_CONTRIBUTOR": ["ACCEPTED_OR_MERGED", "ATTRIBUTABLE_TO_CLAIMANT", "CONTRIBUTION_IDENTIFIABLE", "SUBSTANTIVE_CHANGE"],
    "TECHNICAL_AUTHOR": ["ATTRIBUTABLE_TO_CLAIMANT", "NOT_PROMOTIONAL", "ORIGINAL_AUTHORSHIP_EVIDENCE", "SUBSTANTIVE_TECHNICAL"],
    "SECURITY_RESEARCHER": ["ATTRIBUTABLE_TO_CLAIMANT", "DISCLOSURE_OR_PUBLICATION_EVIDENCE", "IDENTIFIABLE_FINDING",
                            "NO_SENSITIVE_EXPLOIT_DETAILS", "SUBSTANTIVE_REPORT"],
    "COMMUNITY_CREATOR": ["ACTIVITY_NOT_FOLLOWER_COUNT", "ATTRIBUTABLE_TO_CLAIMANT", "ORGANIZER_OR_EDUCATOR_ROLE",
                          "REPEATED_ACTIVITY", "SUBSTANTIVE_ACTIVITY"],
}

for _k in CRITERIA:                                              # audit fix F1: every rubric carries the control-binding criterion
    CRITERIA[_k] = sorted(CRITERIA[_k] + ["CONTROL_LOCATION_MATCHES_HANDLE"])


def module_of(contract=None):
    for name, mod in list(sys.modules.items()):
        if name.endswith("proof_of_impact_badges") and hasattr(mod, "_extract_text"):
            return mod
    raise RuntimeError("contract module not loaded")


def words(seed: str, n: int = 90) -> str:
    return " ".join(f"{seed}w{i}" for i in range(n))


def html_page(seed: str, extra: str = "") -> str:
    return f"<html><head><title>x</title><style>p{{color:red}}</style></head><body><h1>{seed}</h1><p>{words(seed)}</p>{extra}</body></html>"


def crit_json(badge=BADGE, value="MET", **over):
    d = {cid: value for cid in CRITERIA[badge]}
    d.update(over)
    return json.dumps({"criteria": d})


def mock_page(vm, url_regex, body, status=200):
    vm.mock_web(url_regex, {"method": "GET", "status": status, "body": body})


def set_world(vm, marker, seed="alice", extra_pages=True, llm=None, control_same=False):
    """Primary + control (+ 2 extras) pages; LLM mocked for POI-EVAL."""
    vm.clear_mocks()
    mock_page(vm, r"^https://app\.example\.com/", html_page(seed, f"<p>{marker}</p>" if control_same else ""))
    mock_page(vm, r"^https://gist\.example\.org/alice/proof$", html_page("ctrl", f"<pre>{marker}</pre>"))
    if extra_pages:
        mock_page(vm, r"^https://news\.example\.net/review-of-app$", html_page("news"))
        mock_page(vm, r"^https://blog\.example\.io/another-review$", html_page("blog"))
    vm.mock_llm(r"POI-EVAL v1", llm if llm is not None else crit_json())


CH_URL = "https://evidence.example.org/report"


def addr(n):
    from genlayer.types import Address
    return Address(bytes([n]) * 20)


def submit(vm, poi, who, badge=BADGE, primary=P_URL, control=C_URL, extras=(), handle="alice-dev", nonce="n1"):
    with vm.prank(who):
        return poi.submit_claim(badge, primary, control, list(extras), handle, nonce)


def do_eval(vm, poi, who, cid, **kw):
    set_world(vm, poi.get_marker(cid), **kw)
    with vm.prank(who):
        return poi.evaluate_claim(cid)


def in_review(vm, poi, who, **kw):
    cid = submit(vm, poi, who, **kw)
    assert do_eval(vm, poi, who, cid) == "IN_REVIEW"
    return cid


def set_challenge_world(vm, outcome="NOT_SUBSTANTIATED", seed="alice", ch_body=None, ch_status=200, primary_status=200, raw_llm=None):
    vm.clear_mocks()
    mock_page(vm, r"^https://app\.example\.com/", html_page(seed), primary_status)
    mock_page(vm, r"^https://evidence\.example\.org/", ch_body if ch_body is not None else html_page("evid"), ch_status)
    vm.mock_llm(r"POI-CHALLENGE v1", raw_llm if raw_llm is not None else json.dumps({"outcome": outcome}))


def spy_prompts(monkeypatch):
    import genlayer.nondet as nd
    seen = []
    orig = nd.exec_prompt
    monkeypatch.setattr(nd, "exec_prompt", lambda prompt, **kw: (seen.append(prompt), orig(prompt, **kw))[1])
    return seen


def result_of(poi, cid):
    return json.loads(poi.get_claim(cid)["result_json"])
