import json

import pytest

from conftest import to_hex
from helpers import *

DEADLINE_MINUS_1 = "2026-12-27T11:59:59Z"
DEADLINE = "2026-12-27T12:00:00Z"              # claims are evaluated at 2026-12-20T12:00:00Z (+7 days)
STATES = ["SUBMITTED", "IN_REVIEW", "CHALLENGED", "NEEDS_MORE_EVIDENCE", "APPROVED", "REJECTED"]
OPS = ["evaluate", "update", "challenge", "resolve", "finalize"]
EXPECT = {(s, o): ("BAD_STATE", s) for s in STATES for o in OPS}
EXPECT.update({("SUBMITTED", "evaluate"): (None, "IN_REVIEW"), ("SUBMITTED", "update"): (None, "SUBMITTED"),
               ("NEEDS_MORE_EVIDENCE", "update"): (None, "SUBMITTED"), ("IN_REVIEW", "challenge"): (None, "CHALLENGED"),
               ("CHALLENGED", "challenge"): ("CHALLENGE_PENDING", "CHALLENGED"), ("CHALLENGED", "resolve"): (None, "IN_REVIEW"),
               ("IN_REVIEW", "finalize"): (None, "APPROVED"), ("APPROVED", "finalize"): ("ALREADY_FINAL", "APPROVED")})


def make_state(vm, poi, state, alice, bob):
    cid = submit(vm, poi, alice)
    if state == "NEEDS_MORE_EVIDENCE":
        do_eval(vm, poi, alice, cid, llm=crit_json(REAL_IMPLEMENTATION="NOT_MET"))
    elif state == "REJECTED":
        do_eval(vm, poi, alice, cid, llm=crit_json(REAL_IMPLEMENTATION="CONTRADICTED"))
    elif state != "SUBMITTED":
        do_eval(vm, poi, alice, cid)
        if state == "CHALLENGED":
            challenge(vm, poi, bob, cid)
        if state == "APPROVED":
            vm.warp(DEADLINE)
            poi.finalize_claim(cid)
    assert poi.get_claim(cid)["state"] == state
    return cid


@pytest.mark.parametrize("state", STATES)
@pytest.mark.parametrize("op", OPS)
def test_complete_transition_matrix(direct_vm, poi, direct_alice, direct_bob, state, op):
    cid = make_state(direct_vm, poi, state, direct_alice, direct_bob)
    code, after = EXPECT[(state, op)]

    def run():
        if op == "evaluate":
            world(direct_vm, poi.get_marker(cid))
            with direct_vm.prank(direct_alice):
                poi.evaluate_claim(cid)
        elif op == "update":
            with direct_vm.prank(direct_alice):
                poi.update_evidence(cid, "https://github.com/alice-dev/other")
        elif op == "challenge":
            challenge(direct_vm, poi, addr(21), cid)
        elif op == "resolve":
            resolve(direct_vm, poi, cid)
        else:
            direct_vm.warp(DEADLINE)
            poi.finalize_claim(cid)
    if code:
        with direct_vm.expect_revert(code):
            run()
    else:
        run()
    assert poi.get_claim(cid)["state"] == after


def test_deadline_boundaries_and_credential(direct_vm, poi, direct_alice, direct_bob):
    cid = in_review(direct_vm, poi, direct_alice)
    assert poi.get_claim(cid)["review_deadline"] == 1798372800
    direct_vm.warp(DEADLINE_MINUS_1)
    with direct_vm.expect_revert("WINDOW_OPEN"):
        poi.finalize_claim(cid)
    direct_vm.warp(DEADLINE)
    with direct_vm.expect_revert("WINDOW_CLOSED"):
        challenge(direct_vm, poi, direct_bob, cid)
    poi.finalize_claim(cid)
    cred, c = poi.get_credential(cid), poi.get_claim(cid)
    assert cred["claimant"] == to_hex(direct_alice) and cred["criteria_version"] == "3" and cred["status"] == "ACTIVE"
    assert cred["evidence_commit"] == c["primary_commit"] and cred["result_hash"] == c["result_hash"]
    with direct_vm.expect_revert("ALREADY_FINAL"):
        poi.finalize_claim(cid)
    assert poi.get_credential(cid) == cred


def test_challenge_rules(direct_vm, poi, direct_alice, direct_bob):
    cid = in_review(direct_vm, poi, direct_alice)
    for kw, code, who in ((dict(), "SELF_CHALLENGE", direct_alice), (dict(reason="X"), "BAD_REASON", direct_bob), (dict(url="http://x.example.net/a"), "BAD_URL", direct_bob),
                          (dict(url=REPO), "CHALLENGE_EVIDENCE_IS_CLAIM_EVIDENCE", direct_bob)):
        with direct_vm.expect_revert(code):
            challenge(direct_vm, poi, who, cid, **kw)
    for i, who in enumerate([addr(11), addr(12), addr(13), addr(14)], start=1):      # no global cap: a claim cannot be immunised
        assert challenge(direct_vm, poi, who, cid) == i
        assert resolve(direct_vm, poi, cid) == "IN_REVIEW"
    with direct_vm.expect_revert("ALREADY_CHALLENGED"):
        challenge(direct_vm, poi, addr(11), cid)


def test_challenge_outcomes(direct_vm, poi, direct_alice, direct_bob):
    cid = in_review(direct_vm, poi, direct_alice)
    challenge(direct_vm, poi, direct_bob, cid)
    with direct_vm.expect_revert("CHALLENGE_INDETERMINATE"):
        resolve(direct_vm, poi, cid, outcome="INDETERMINATE")
    with direct_vm.expect_revert("LLM_ERROR"):
        resolve(direct_vm, poi, cid, raw_llm='{"outcome": "YES"}')
    assert resolve(direct_vm, poi, cid, outcome="SUBSTANTIATED") == "REJECTED"
    assert poi.get_challenge(cid, 1)["state"] == "SUBSTANTIATED" and direct_vm.run_validator() is True
    with direct_vm.expect_revert("REJECTED_EVIDENCE_REUSE"):
        submit(direct_vm, poi, direct_alice, nonce="again")


@pytest.mark.parametrize("kw", [dict(seed="edited"), dict(repo={"owner": {"login": "someone"}}), dict(status={"repo": 404})])
def test_evidence_that_changed_needs_a_new_version(direct_vm, poi, direct_alice, direct_bob, kw):
    cid = in_review(direct_vm, poi, direct_alice)
    old = poi.get_claim(cid)["primary_commit"]
    challenge(direct_vm, poi, direct_bob, cid)
    assert resolve(direct_vm, poi, cid, outcome="SUBSTANTIATED", **kw) == "NEEDS_MORE_EVIDENCE"
    assert poi.get_challenge(cid, 1)["state"] == "SUPERSEDED"
    with direct_vm.prank(direct_alice):
        assert poi.update_evidence(cid, REPO) == 2
    assert poi.get_evidence_version(cid, 1)["primary_commit"] == old
    assert do_eval(direct_vm, poi, direct_alice, cid) == "IN_REVIEW"
    assert challenge(direct_vm, poi, direct_bob, cid) == 2                              # same wallet may challenge the new version


def test_dead_challenger_url_blocks_only_until_grace_ends(direct_vm, poi, direct_alice, direct_bob):
    cid = in_review(direct_vm, poi, direct_alice)
    challenge(direct_vm, poi, direct_bob, cid)
    direct_vm.warp(DEADLINE_MINUS_1)
    with direct_vm.expect_revert("TRANSIENT"):
        resolve(direct_vm, poi, cid, ch_status=503)
    direct_vm.warp(DEADLINE)
    assert resolve(direct_vm, poi, cid, ch_status=503) == "IN_REVIEW"
    r = json.loads(poi.get_challenge(cid, 1)["result_json"])
    assert r["sources"][1]["status"] == "UNREACHABLE" and r["outcome"] == "NOT_SUBSTANTIATED"
    assert poi.get_claim(cid)["review_deadline"] == 1798372800 + 48 * 3600            # others still get 48 h


def test_access_control_versions_and_repeats(direct_vm, poi, direct_alice, direct_bob):
    cid = submit(direct_vm, poi, direct_alice)
    world(direct_vm, poi.get_marker(cid))
    with direct_vm.prank(direct_bob), direct_vm.expect_revert("NOT_CLAIMANT"):
        poi.evaluate_claim(cid)
    with direct_vm.prank(direct_bob), direct_vm.expect_revert("NOT_CLAIMANT"):
        poi.update_evidence(cid, REPO)
    for v in range(2, 6):
        with direct_vm.prank(direct_alice):
            assert poi.update_evidence(cid, f"https://github.com/alice-dev/v{v}") == v
    with direct_vm.prank(direct_alice), direct_vm.expect_revert("TOO_MANY_VERSIONS"):
        poi.update_evidence(cid, REPO)
    assert submit(direct_vm, poi, direct_alice, nonce="fresh") == 2                    # abandoned URL is free again
    with direct_vm.prank(direct_alice), direct_vm.expect_revert("TOO_MANY_VERSIONS"):
        poi.update_evidence(cid, REPO)
    for bad in (0, -1, 99):
        with direct_vm.expect_revert("NOT_FOUND"):
            poi.finalize_claim(bad)


def test_update_cannot_collide_with_another_active_claim(direct_vm, poi, direct_alice):
    a = submit(direct_vm, poi, direct_alice)
    submit(direct_vm, poi, direct_alice, primary="https://github.com/alice-dev/two", nonce="2")
    with direct_vm.prank(direct_alice), direct_vm.expect_revert("ACTIVE_CLAIM_EXISTS"):
        poi.update_evidence(a, "https://github.com/Alice-Dev/TWO")
