"""Real-engine scenarios for contracts/proof_of_impact_badges.py (deterministic paths: storage, Keccak256 in WASM, calldata, time source).
    source .real-engine/env.sh && python tools/real_engine/services.py up --llm && python tools/real_engine/poi_check.py contracts/proof_of_impact_badges.py"""
import asyncio, json, os, pickle, shutil, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gvm_harness as h
from origin import calldata as gc
from origin.calldata import Address

A = Address("0x" + "11" * 20)
B = Address("0x" + "22" * 20)
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {name}  {detail}")


def cd(method, *args):
    return gc.encode({"": method, "args": list(args)})


async def call(sp, method, *args, write=False, sender=A, is_sync=True, lpd=None):
    t0 = time.time()
    r = await h._execute(sp, code=None, calldata=cd(method, *args), sender=sender, apply_changes=write, is_sync=is_sync, leader_public_data=lpd)
    r.elapsed = time.time() - t0
    return r


def data(r):
    return r.result_data


async def main():
    code = Path(sys.argv[1]).read_bytes()
    dep, sch = await h.deploy_then_call(code)
    schema = json.loads(sch.result_data) if sch is not None and isinstance(sch.result_data, str) else {}
    check("deploy (zero args) + #get-schema on the REAL executor", dep.result_kind.name == "RETURN" and sch.result_kind.name == "RETURN",
          f"{len(schema.get('methods', {}))} methods")
    work = Path(tempfile.mkdtemp())
    sp = work / "s.pickle"
    sp.write_bytes(pickle.dumps(h.MockStorage()))
    r = await h._execute(sp, code=code, calldata=gc.encode({}), sender=A)
    check("constructor runs and storage layout is accepted", r.result_kind.name == "RETURN", r.result_kind.name)

    P, C = "https://app.example.com/", "https://gist.example.org/alice/proof"
    r = await call(sp, "submit_claim", "LIVE_BUILDER", P, C, [], "alice-dev", "n1", write=True)
    check("submit_claim returns claim id 1 (list[str] calldata, TreeMap[u256,...], dataclass storage)", r.result_kind.name == "RETURN" and data(r) == 1,
          f"{r.result_kind.name} {str(data(r))[:100]} {r.elapsed:.2f}s")
    r = await call(sp, "get_claim", 1)
    d = data(r) if isinstance(data(r), dict) else {}
    check("get_claim reads it back", d.get("state") == "SUBMITTED" and d.get("claimant") == A.as_hex if hasattr(A, "as_hex") else d.get("state") == "SUBMITTED", str(d)[:160])
    ts = d.get("submitted_at", 0)
    check("transaction time is readable via gl.message.raw['datetime'] (host sent 2026-11-25T00:00:00Z)", ts == 1795564800, f"submitted_at={ts}")
    r = await call(sp, "get_marker", 1)
    m = data(r)
    check("marker (Keccak256 in the real WASM runtime) has the expected shape", isinstance(m, str) and m.startswith("poi1-") and len(m) == 37, f"{m} {r.elapsed:.2f}s")
    r = await call(sp, "get_marker", 1, sender=B)
    check("marker is independent of who calls the view", data(r) == m)
    r = await call(sp, "submit_claim", "LIVE_BUILDER", P, C, [], "alice-dev", "n1", write=True)
    check("exact retry is idempotent (same id)", r.result_kind.name == "RETURN" and data(r) == 1, str(data(r)))
    r = await call(sp, "submit_claim", "LIVE_BUILDER", P, C, [], "alice-dev", "n2", write=True)
    check("same evidence + new nonce reverts ACTIVE_CLAIM_EXISTS", r.result_kind.name != "RETURN" and "ACTIVE_CLAIM_EXISTS" in str(data(r)), f"{r.result_kind.name} {str(data(r))[:80]}")
    r = await call(sp, "submit_claim", "LIVE_BUILDER", "http://app.example.com/", C, [], "alice-dev", "n3", write=True)
    check("http URL reverts BAD_URL", r.result_kind.name != "RETURN" and "BAD_URL" in str(data(r)), str(data(r))[:80])
    r = await call(sp, "submit_claim", "TECHNICAL_AUTHOR", P, C, [], "bob", "n1", write=True, sender=B)
    check("other wallet, same evidence: allowed, id 2", r.result_kind.name == "RETURN" and data(r) == 2, str(data(r)))
    r = await call(sp, "get_marker", 2)
    check("markers differ per claim", data(r) != m)
    r = await call(sp, "list_claims_by_claimant", "0x" + "11" * 20, 0, 50)
    check("list_claims_by_claimant paginates", data(r) == [1], str(data(r)))
    r = await call(sp, "get_catalog")
    check("get_catalog / get_limits readable", r.result_kind.name == "RETURN" and "LIVE_BUILDER" in str(data(r)) and (await call(sp, "get_limits")).result_kind.name == "RETURN")
    r = await call(sp, "get_claim", 99)
    check("unknown claim reverts NOT_FOUND", r.result_kind.name != "RETURN" and "NOT_FOUND" in str(data(r)), str(data(r))[:80])
    r = await call(sp, "evaluate_claim", 1, write=True, is_sync=False)
    print(f"[INFO] evaluate_claim on this harness (no web module): {r.result_kind.name} {str(data(r))[:200]} | vm_error={getattr(r, 'vm_error_description', None)}")
    print(f"\n{sum(results)}/{len(results)} checks behaved as expected on the real engine")
    sys.exit(0 if all(results) else 1)


asyncio.run(main())
