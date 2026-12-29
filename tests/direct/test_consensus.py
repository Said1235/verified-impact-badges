import copy
import json

import pytest

from helpers import *


@pytest.fixture
def ev(direct_vm, poi, direct_alice):
    cid = in_review(direct_vm, poi, direct_alice)
    return cid, result_of(poi, cid)


def snapshot(poi, cid):
    c = poi.get_claim(cid)
    return {"claim_id": cid, "evidence_version": c["evidence_version"], "badge": c["badge"], "criteria_version": c["criteria_version"]}


@pytest.mark.parametrize("kw", [dict(llm=crit_json(REAL_IMPLEMENTATION="NOT_MET")), dict(seed="changed"), dict(bio="gone"),
                                dict(repo={"owner": {"login": "x"}}), dict(repo_commits=commits("x", "x")), dict(status={"user": 503}),
                                dict(status={"readme": 404}), dict(llm="garbage")])
def test_validator_disagrees_on_every_material_difference(direct_vm, poi, ev, kw):
    cid, _ = ev
    assert direct_vm.run_validator() is True
    world(direct_vm, poi.get_marker(cid), **kw)
    assert direct_vm.run_validator() is False


def test_leader_failure_is_never_agreed_with(direct_vm, poi, ev):
    with pytest.raises(Exception, match="LEADER_FAILED_VALIDATOR_OK"):
        direct_vm.run_validator(leader_error=Exception("[TRANSIENT] SOURCE_UNAVAILABLE"))


MUTATIONS = {
    "extra_key": (lambda r: r.update(note="x"), "KEYS"), "claim_id_other": (lambda r: r.update(claim_id=2), "CLAIM_ID"),
    "claim_id_bool": (lambda r: r.update(claim_id=True), "CLAIM_ID"), "version": (lambda r: r.update(evidence_version=2), "EVIDENCE_VERSION"),
    "badge": (lambda r: r.update(badge="TECHNICAL_AUTHOR"), "BADGE"), "criteria_version": (lambda r: r.update(criteria_version="1"), "BADGE"),
    "schema": (lambda r: r.update(schema_version=2), "HEADER"), "control_value": (lambda r: r.update(control="MAYBE"), "CONTROL"),
    "control_flip": (lambda r: r.update(control="NOT_FOUND"), "CRITERIA_UNEXPECTED"),
    "proven_without_ok_proof": (lambda r: r["sources"][1].update(status="HTTP_4XX", commit=""), "CONTROL"),
    "decision": (lambda r: r.update(decision="NOT_SUPPORTED"), "DECISION"), "reasons": (lambda r: r.update(reasons=["x"]), "DECISION"),
    "criterion_value": (lambda r: r["criteria"][0].__setitem__(1, "NOT_MET"), "DECISION"), "criteria_order": (lambda r: r["criteria"].reverse(), "CRITERIA_ITEM"),
    "criteria_dropped": (lambda r: r["criteria"].pop(), "CRITERIA_SET"), "commit_bad": (lambda r: r["sources"][0].update(commit="zz"), "SOURCE_COMMIT"),
    "source_dropped": (lambda r: r["sources"].pop(), "SOURCE_ORDER"), "source_key": (lambda r: r["sources"][0].update(x=1), "SOURCE_KEYS"),
    "unreachable": (lambda r: r["sources"][1].update(status="UNREACHABLE", commit=""), "SOURCE_STATUS"),
}


@pytest.mark.parametrize("name", list(MUTATIONS))
def test_tampered_results_are_rejected_structurally_and_by_the_validator(direct_vm, poi, ev, name):
    m = module_of(poi)
    cid, r = ev
    fn, code = MUTATIONS[name]
    bad = copy.deepcopy(r)
    fn(bad)
    assert m._check_eval(r, snapshot(poi, cid)) == ""
    assert m._check_eval(bad, snapshot(poi, cid)) == code
    assert direct_vm.run_validator(leader_result=bad) is False


@pytest.mark.parametrize("field", [lambda r: r["sources"][0].update(commit="0" * 64), lambda r: r["sources"][1].update(commit="0" * 64),
                                   lambda r: r["sources"][0].update(chars=1)])
def test_structurally_valid_but_false_results_are_caught_by_recomputation(direct_vm, poi, ev, field):
    cid, r = ev
    bad = copy.deepcopy(r)
    field(bad)
    assert direct_vm.run_validator(leader_result=bad) is False


def test_missing_fields_and_non_objects(direct_vm, poi, ev):
    cid, r = ev
    for key in r:
        bad = copy.deepcopy(r)
        del bad[key]
        assert direct_vm.run_validator(leader_result=bad) is False
    for bad in (None, [], "SUPPORTED", 1, {}):
        assert direct_vm.run_validator(leader_result=bad) is False


def test_post_consensus_check_blocks_a_foreign_result(direct_vm, poi, direct_alice, direct_bob, monkeypatch):
    m = module_of(poi)
    c1 = in_review(direct_vm, poi, direct_alice)
    foreign = result_of(poi, c1)
    c2 = submit(direct_vm, poi, direct_bob, handle="bob")
    direct_vm.check_pickling = False
    monkeypatch.setattr(m, "_run_evaluation", lambda s: copy.deepcopy(foreign))
    with direct_vm.prank(direct_bob), direct_vm.expect_revert("RESULT_INVALID"):
        poi.evaluate_claim(c2)
    assert poi.get_claim(c2)["state"] == "SUBMITTED"


def test_challenge_result_is_checked_field_by_field(direct_vm, poi, direct_alice, direct_bob, monkeypatch):
    m = module_of(poi)
    cid = in_review(direct_vm, poi, direct_alice)
    challenge(direct_vm, poi, direct_bob, cid)
    resolve(direct_vm, poi, cid)
    r = json.loads(poi.get_challenge(cid, 1)["result_json"])
    s = {"claim_id": cid, "challenge_index": 1, "evidence_version": 1, "reason": "FAKE_EVIDENCE",
         "primary_commit": poi.get_claim(cid)["primary_commit"], "grace_over": False}
    assert m._check_challenge(r, s) == "" and direct_vm.run_validator() is True
    for fn, code in ((lambda x: x.update(extra=1), "KEYS"), (lambda x: x.update(claim_id=9), "CLAIM_ID"), (lambda x: x.update(challenge_index=2), "CHALLENGE_INDEX"),
                     (lambda x: x.update(reason="PLAGIARISM"), "BINDING"), (lambda x: x.update(kind="EVALUATION"), "HEADER"),
                     (lambda x: x.update(primary_unchanged=False), "UNCHANGED"), (lambda x: x.update(outcome="EVIDENCE_CHANGED"), "OUTCOME"),
                     (lambda x: x["sources"].reverse(), "SOURCE_ORDER"), (lambda x: x["sources"][1].update(status="UNREACHABLE", commit=""), "GRACE")):
        bad = copy.deepcopy(r)
        fn(bad)
        assert m._check_challenge(bad, s) == code
        assert direct_vm.run_validator(leader_result=bad) is False
    challenge_world(direct_vm, outcome="SUBSTANTIATED")
    assert direct_vm.run_validator() is False
    challenge_world(direct_vm)
    with pytest.raises(Exception, match="LEADER_FAILED_VALIDATOR_OK"):
        direct_vm.run_validator(leader_error=Exception("[TRANSIENT] x"))
    c2 = submit(direct_vm, poi, direct_bob, handle="bob")
    do_eval(direct_vm, poi, direct_bob, c2)
    challenge(direct_vm, poi, direct_alice, c2)
    direct_vm.check_pickling = False
    monkeypatch.setattr(m, "_run_challenge", lambda snap: copy.deepcopy(r))
    challenge_world(direct_vm, handle="bob")
    with direct_vm.expect_revert("RESULT_INVALID"):
        poi.resolve_challenge(c2)
