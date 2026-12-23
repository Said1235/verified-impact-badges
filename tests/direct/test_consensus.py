import copy
import json

import pytest

from helpers import *


@pytest.fixture
def ev(direct_vm, poi, direct_alice):
    cid = in_review(direct_vm, poi, direct_alice)
    return cid, result_of(poi, cid)


def _validator_with(vm, poi, cid, **kw):
    vm.clear_mocks()
    set_world(vm, kw.pop("marker", poi.get_marker(cid)), **kw)
    return vm.run_validator()


def test_validator_agrees_with_identical_independent_observation(direct_vm, poi, ev):
    assert direct_vm.run_validator() is True


# ---------------------------------------------------------------- the validator's own world differs (TEST A/B/C/G)
@pytest.mark.parametrize("label,kw", [
    ("one_criterion_differs", dict(llm=crit_json(REAL_IMPLEMENTATION="NOT_MET"))),
    ("criterion_contradicted", dict(llm=crit_json(SUBSTANTIVE_PRODUCT="CONTRADICTED"))),
    ("all_indeterminate", dict(llm=crit_json(value="INDETERMINATE"))),
    ("evidence_content_changed", dict(seed="mallory")),
    ("control_marker_absent", dict(marker="poi1-not-the-marker")),
])
def test_validator_disagrees_on_every_decision_relevant_difference(direct_vm, poi, ev, label, kw):
    cid, _ = ev
    assert _validator_with(direct_vm, poi, cid, **kw) is False


def test_validator_disagrees_when_it_cannot_reproduce_the_sources(direct_vm, poi, ev):
    cid, _ = ev
    marker = poi.get_marker(cid)
    for status in (404, 301, 503, 500, 429):                                  # unusable / transient on the validator side
        direct_vm.clear_mocks()
        mock_page(direct_vm, r"^https://app\.example\.com/", "x", status)
        mock_page(direct_vm, r"^https://gist\.example\.org/", html_page("ctrl", marker))
        direct_vm.mock_llm(r"POI-EVAL v1", crit_json())
        assert direct_vm.run_validator() is False


def test_validator_llm_failure_is_disagreement(direct_vm, poi, ev):
    cid, _ = ev
    for bad in ("garbage", "", crit_json(REAL_IMPLEMENTATION="MAYBE")):
        assert _validator_with(direct_vm, poi, cid, llm=bad) is False


def test_validator_must_reproduce_source_independence(direct_vm, poi, direct_alice):                      # TEST A scenario
    cid = submit(direct_vm, poi, direct_alice, badge="COMMUNITY_CREATOR", extras=[X1_URL])
    assert do_eval(direct_vm, poi, direct_alice, cid, llm=crit_json("COMMUNITY_CREATOR")) == "IN_REVIEW"   # leader: 2 independent sources
    assert result_of(poi, cid)["independent_sources"] == 2 and direct_vm.run_validator() is True
    direct_vm.clear_mocks()                                                                                  # validator: the 2nd source is a mirror
    mock_page(direct_vm, r"^https://app\.example\.com/", html_page("alice"))
    mock_page(direct_vm, r"^https://news\.example\.net/", html_page("alice"))
    mock_page(direct_vm, r"^https://gist\.example\.org/", html_page("c", poi.get_marker(cid)))
    direct_vm.mock_llm(r"POI-EVAL v1", crit_json("COMMUNITY_CREATOR"))
    assert direct_vm.run_validator() is False


# ---------------------------------------------------------------- the leader's result is tampered / malformed
def _mut(fn):
    def apply(r):
        fn(r)
        return r
    return apply


MUTATIONS = {
    "extra_key": _mut(lambda r: r.update(recommendation="R1")),
    "float_score": _mut(lambda r: r.update(trust_score=0.93)),
    "claim_id_str": _mut(lambda r: r.update(claim_id="1")),
    "claim_id_bool": _mut(lambda r: r.update(claim_id=True)),
    "claim_id_other": _mut(lambda r: r.update(claim_id=2)),
    "evidence_version": _mut(lambda r: r.update(evidence_version=2)),
    "badge": _mut(lambda r: r.update(badge="TECHNICAL_AUTHOR")),
    "criteria_version": _mut(lambda r: r.update(criteria_version="2")),
    "schema_version": _mut(lambda r: r.update(schema_version=2)),
    "kind": _mut(lambda r: r.update(kind="CHALLENGE")),
    "control_bad": _mut(lambda r: r.update(control="MAYBE")),
    "control_flip": _mut(lambda r: r.update(control="NOT_FOUND")),
    "independent_3": _mut(lambda r: r.update(independent_sources=3)),
    "independent_0": _mut(lambda r: r.update(independent_sources=0)),
    "independent_bool": _mut(lambda r: r.update(independent_sources=True)),
    "decision_flip": _mut(lambda r: r.update(decision="NOT_SUPPORTED")),
    "decision_unknown": _mut(lambda r: r.update(decision="APPROVED")),
    "reasons_forged": _mut(lambda r: r.update(reasons=["SOURCE_UNUSABLE"])),
    "reasons_extra_prose": _mut(lambda r: r.update(reasons=["Looks great to me"])),
    "criteria_flip_keeps_decision": _mut(lambda r: r["criteria"][0].__setitem__(1, "NOT_MET")),
    "criteria_reordered": _mut(lambda r: r["criteria"].reverse()),
    "criteria_dropped": _mut(lambda r: r["criteria"].pop()),
    "criteria_empty": _mut(lambda r: r.update(criteria=[])),
    "criteria_enum": _mut(lambda r: r["criteria"][0].__setitem__(1, "met")),
    "criteria_item_shape": _mut(lambda r: r["criteria"].__setitem__(0, ["ONLY_ID"])),
    "source_commit_valid_but_different": _mut(lambda r: r["sources"][0].update(commit="0" * 64)),
    "source_commit_malformed": _mut(lambda r: r["sources"][0].update(commit="zz")),
    "source_chars": _mut(lambda r: r["sources"][0].update(chars=r["sources"][0]["chars"] + 1)),
    "source_status": _mut(lambda r: r["sources"][0].update(status="HTTP_4XX")),
    "source_extra_key": _mut(lambda r: r["sources"][0].update(note="x")),
    "source_role": _mut(lambda r: r["sources"][0].update(role="CONTROL")),
    "source_dropped": _mut(lambda r: r["sources"].pop()),
    "sources_dup": _mut(lambda r: r["sources"].append(copy.deepcopy(r["sources"][0]))),
    "sources_not_list": _mut(lambda r: r.update(sources={})),
}


@pytest.mark.parametrize("name", list(MUTATIONS))
def test_any_tampered_leader_result_is_never_accepted(direct_vm, poi, ev, name):
    cid, r = ev
    tampered = MUTATIONS[name](copy.deepcopy(r))
    assert direct_vm.run_validator(leader_result=tampered) is False


@pytest.mark.parametrize("key", sorted(["schema_version", "kind", "claim_id", "evidence_version", "badge", "criteria_version", "sources",
                                        "control", "independent_sources", "criteria", "decision", "reasons"]))
def test_missing_field_is_never_equivalent_to_present(direct_vm, poi, ev, key):
    cid, r = ev
    r = copy.deepcopy(r)
    del r[key]
    assert direct_vm.run_validator(leader_result=r) is False


@pytest.mark.parametrize("bad", [None, [], "SUPPORTED", 7, True, {}])
def test_non_dict_leader_result_is_rejected(direct_vm, poi, ev, bad):
    assert direct_vm.run_validator(leader_result=bad) is False


def test_stored_result_has_no_free_text_or_unverified_fields(poi, ev):
    m = module_of(poi)
    cid, r = ev
    assert set(r) == m.EVAL_KEYS
    assert all(x in m.REASON_CODES for x in r["reasons"]) and r["decision"] in ("SUPPORTED", "NOT_SUPPORTED", "INCONCLUSIVE")

    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        else:
            assert not isinstance(o, float) and o is not None
    walk(r)


def test_canonicalisation_is_order_independent(poi):
    m = module_of(poi)
    assert m._canonical({"b": [1, {"y": 2, "x": 1}], "a": 0}) == m._canonical({"a": 0, "b": [1, {"x": 1, "y": 2}]})


# ---------------------------------------------------------------- TEST E / F : stale or foreign results
def test_stale_result_from_another_claim_or_version_cannot_be_applied(direct_vm, poi, direct_alice, direct_bob):
    c1 = in_review(direct_vm, poi, direct_alice)
    r1 = result_of(poi, c1)
    c2 = submit(direct_vm, poi, direct_bob, handle="bob")
    do_eval(direct_vm, poi, direct_bob, c2)
    assert direct_vm.run_validator(leader_result=r1) is False                                     # claim 1's result vs claim 2's snapshot
    c3 = submit(direct_vm, poi, direct_alice, primary="https://app.example.com/v", nonce="v")
    do_eval(direct_vm, poi, direct_alice, c3, llm=crit_json(REAL_IMPLEMENTATION="NOT_MET"))
    old = result_of(poi, c3)
    with direct_vm.prank(direct_alice):
        assert poi.update_evidence(c3, "https://app.example.com/v2", C_URL, []) == 2
    do_eval(direct_vm, poi, direct_alice, c3)
    assert direct_vm.run_validator(leader_result=old) is False                                    # version-1 result vs version-2 snapshot


def test_post_consensus_check_blocks_a_result_for_another_claim(direct_vm, poi, direct_alice, direct_bob, monkeypatch):
    m = module_of(poi)
    c1 = in_review(direct_vm, poi, direct_alice)
    r1 = result_of(poi, c1)
    c2 = submit(direct_vm, poi, direct_bob, handle="bob")
    direct_vm.check_pickling = False
    monkeypatch.setattr(m, "_run_evaluation", lambda s: copy.deepcopy(r1))                         # even if consensus "agreed" on it
    with direct_vm.prank(direct_bob), direct_vm.expect_revert("RESULT_INVALID"):
        poi.evaluate_claim(c2)
    assert poi.get_claim(c2)["state"] == "SUBMITTED" and poi.get_claim(c2)["result_json"] == ""
    assert poi.get_claim(c1)["result_json"] == json.dumps(r1, sort_keys=True, separators=(",", ":"))      # claim 1 untouched


def test_failed_operation_with_a_previous_result_on_file_reports_nothing_new(direct_vm, poi, direct_alice):         # TEST F
    c1 = in_review(direct_vm, poi, direct_alice)
    c2 = submit(direct_vm, poi, direct_alice, primary="https://app.example.com/other", nonce="o")
    set_world(direct_vm, poi.get_marker(c2))
    direct_vm.clear_mocks()
    mock_page(direct_vm, r"^https://app\.example\.com/", "x", 503)
    with direct_vm.prank(direct_alice), direct_vm.expect_revert("TRANSIENT"):
        poi.evaluate_claim(c2)
    assert poi.get_claim(c2)["state"] == "SUBMITTED" and poi.get_claim(c1)["state"] == "IN_REVIEW"
    with pytest.raises(Exception, match="NOT_FOUND"):
        poi.get_credential(c2)


# ---------------------------------------------------------------- TEST P : leader / validator errors
def test_leader_failure_is_never_agreed_with(direct_vm, poi, ev):
    with pytest.raises(Exception, match="LLM_ERROR.*LEADER_FAILED_VALIDATOR_OK|LEADER_FAILED_VALIDATOR_OK"):
        direct_vm.run_validator(leader_error=Exception("[TRANSIENT] SOURCE_UNAVAILABLE"))             # leader failed, validator succeeded


def test_both_nodes_hit_the_same_transient_failure(direct_vm, poi, ev):
    m = module_of(poi)
    cid, _ = ev
    direct_vm.clear_mocks()
    mock_page(direct_vm, r"^https://app\.example\.com/", "x", 503)
    with pytest.raises(Exception) as e:
        direct_vm.run_validator(leader_error=Exception("[TRANSIENT] SOURCE_UNAVAILABLE"))
    assert "[TRANSIENT]" in str(e.value)                                                               # validator raises its own transient error
    UE = m.gl.vm.UserError
    assert m._compare_user_errors(UE("[TRANSIENT] SOURCE_UNAVAILABLE"), UE(str(e.value.data if hasattr(e.value, "data") else e.value))) is True


def test_leader_llm_error_vs_validator_llm_error_is_not_agreement(direct_vm, poi, ev):
    m = module_of(poi)
    cid, _ = ev
    direct_vm.clear_mocks()
    set_world(direct_vm, poi.get_marker(cid), llm="garbage")
    with pytest.raises(Exception, match="LLM_ERROR"):
        direct_vm.run_validator(leader_error=Exception("[LLM_ERROR] MALFORMED_JSON"))
    UE = m.gl.vm.UserError
    assert m._compare_user_errors(UE("[LLM_ERROR] MALFORMED_JSON"), UE("[LLM_ERROR] MALFORMED_JSON")) is False


# ---------------------------------------------------------------- the structural check rejects BY ITSELF (not only via equality)
def _snapshot(poi, cid):
    c = poi.get_claim(cid)
    return {"claim_id": c["claim_id"], "evidence_version": c["evidence_version"], "badge": c["badge"], "criteria_version": c["criteria_version"],
            "handle": c["handle"], "primary_url": c["primary_url"], "control_url": c["control_url"], "extra_urls": c["extra_urls"],
            "marker": poi.get_marker(cid)}


EXPECTED_CODE = {
    "extra_key": "KEYS", "float_score": "KEYS", "claim_id_str": "CLAIM_ID", "claim_id_bool": "CLAIM_ID", "claim_id_other": "CLAIM_ID",
    "evidence_version": "EVIDENCE_VERSION", "badge": "BADGE", "criteria_version": "BADGE", "schema_version": "HEADER", "kind": "HEADER",
    "control_bad": "CONTROL", "independent_3": "INDEPENDENT", "independent_0": "INDEPENDENT", "independent_bool": "INDEPENDENT",
    "decision_flip": "DECISION", "decision_unknown": "DECISION", "reasons_forged": "DECISION", "reasons_extra_prose": "DECISION",
    "criteria_flip_keeps_decision": "DECISION", "criteria_reordered": "CRITERIA_ITEM", "criteria_dropped": "CRITERIA_SET",
    "criteria_empty": "CRITERIA_SET", "criteria_enum": "CRITERIA_ITEM", "criteria_item_shape": "CRITERIA_ITEM",
    "source_commit_malformed": "SOURCE_COMMIT", "source_status": "SOURCE_COMMIT", "source_extra_key": "SOURCE_KEYS", "source_role": "SOURCE_ORDER",
    "source_dropped": "CONTROL_MISSING", "sources_dup": "SOURCES", "sources_not_list": "SOURCES",
}


@pytest.mark.parametrize("name", list(EXPECTED_CODE))
def test_check_eval_rejects_each_tampering_with_the_right_reason(poi, ev, name):
    m = module_of(poi)
    cid, r = ev
    s = _snapshot(poi, cid)
    assert m._check_eval(r, s) == ""
    assert m._check_eval(MUTATIONS[name](copy.deepcopy(r)), s) == EXPECTED_CODE[name]


def test_check_eval_accepts_only_consistent_non_trivial_results(poi, ev):
    m = module_of(poi)
    cid, r = ev
    s = _snapshot(poi, cid)
    assert m._check_eval(MUTATIONS["control_flip"](copy.deepcopy(r)), s) == "CRITERIA_UNEXPECTED"      # criteria present although the gate fails
    for mutation in ("source_commit_valid_but_different", "source_chars"):
        assert m._check_eval(MUTATIONS[mutation](copy.deepcopy(r)), s) == ""                           # structurally valid: only equality catches it


def test_check_challenge_rejects_inconsistent_outcomes(direct_vm, poi, direct_alice, direct_bob):
    from test_lifecycle import challenge, resolve
    m = module_of(poi)
    cid = in_review(direct_vm, poi, direct_alice)
    challenge(direct_vm, poi, direct_bob, cid)
    resolve(direct_vm, poi, cid, outcome="NOT_SUBSTANTIATED")
    c = poi.get_claim(cid)
    r = json.loads(poi.get_challenge(cid, 1)["result_json"])
    s = {"claim_id": cid, "challenge_index": 1, "evidence_version": 1, "reason": "FAKE_EVIDENCE", "primary_commit": c["primary_commit"], "grace_over": False}
    assert m._check_challenge(r, s) == ""
    cases = {
        "UNCHANGED": [lambda x: x.update(primary_unchanged=False), lambda x: x.update(primary_unchanged=1)],
        "OUTCOME": [lambda x: x.update(outcome="EVIDENCE_CHANGED"), lambda x: x.update(outcome="MAYBE"), lambda x: x.update(outcome="SUBSTANTIATED") or x["sources"][1].update(status="HTTP_4XX", commit="")],
        "CLAIM_ID": [lambda x: x.update(claim_id=9)], "CHALLENGE_INDEX": [lambda x: x.update(challenge_index=2)],
        "BINDING": [lambda x: x.update(reason="PLAGIARISM"), lambda x: x.update(evidence_version=2)], "KEYS": [lambda x: x.update(extra=1)],
        "HEADER": [lambda x: x.update(kind="EVALUATION")], "SOURCE_ORDER": [lambda x: x["sources"].reverse()],
    }
    for code, muts in cases.items():
        for mut in muts:
            t = copy.deepcopy(r)
            mut(t)
            assert m._check_challenge(t, s) == code, (code, t)
