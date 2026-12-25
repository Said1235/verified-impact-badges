from helpers import *
from conftest import to_hex


def test_smoke_happy_path(direct_vm, poi, direct_alice):
    with direct_vm.prank(direct_alice):
        cid = poi.submit_claim(BADGE, P_URL, C_URL, [], "alice-dev", "n1")
    assert cid == 1
    marker = poi.get_marker(cid)
    set_world(direct_vm, marker)
    with direct_vm.prank(direct_alice):
        assert poi.evaluate_claim(cid) == "IN_REVIEW"
    c = poi.get_claim(cid)
    print(c)
    assert c["result_decision"] == "SUPPORTED"
    assert direct_vm.run_validator() is True
