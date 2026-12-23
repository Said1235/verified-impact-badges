import pytest


def to_hex(addr) -> str:
    """Fixtures can be raw 20-byte values before deployment; normalise to a 0x checksummed string."""
    from genlayer.types import Address
    return Address(addr).as_hex if not hasattr(addr, "as_hex") else addr.as_hex


@pytest.fixture(autouse=True)
def faithful_llm_mock(monkeypatch):
    """WORKAROUND for genlayer-test 0.30.0 + GenVM v0.4: the stock mock auto-parses JSON-looking strings into
    dicts, but the v0.4 SDK requires the node's answer to be TEXT, so every JSON-valued mock fails with
    'text result is not a string'. Deliver the mocked string unparsed, like the real node does."""
    import gltest.direct.wasi_mock as wm

    original = wm._handle_llm_request

    def faithful(vm, data):
        response = vm._match_llm_mock(data.get("prompt", ""))
        if response is not None:
            return {"ok": response}
        return original(vm, data)

    monkeypatch.setattr(wm, "_handle_llm_request", faithful)


@pytest.fixture
def poi(direct_vm, direct_deploy):
    contract = direct_deploy("contracts/proof_of_impact_badges.py")      # zero-argument deployment
    direct_vm.check_pickling = True                                      # leader_fn / validator_fn must be cloudpickle-able
    original_warp = direct_vm.warp

    def warp(ts):
        """genlayer-test 0.30.0 `warp` only patches datetime.now(); the contract reads the transaction time from
        gl.message.raw["datetime"] (the SDK's documented deterministic source), so move both."""
        original_warp(ts)
        import genlayer.message as gm
        gm.raw["datetime"] = ts

    direct_vm.warp = warp
    direct_vm.warp("2026-12-20T12:00:00Z")
    return contract
