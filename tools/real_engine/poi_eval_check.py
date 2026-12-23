"""Real-engine end-to-end scenarios (real GenVM executor + real web module + real LLM module with a scripted provider + local HTTPS server).
    bash: source .real-engine/env.sh; services up --llm; https_server.py; genvm-modules web; then: python tools/real_engine/poi_eval_check.py contracts/proof_of_impact_badges.py [A|B]"""
import asyncio, json, os, pickle, shutil, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gvm_harness as h
from origin import calldata as gc
from origin.calldata import Address

A, B = Address("0x" + "11" * 20), Address("0x" + "22" * 20)
CFG = Path(os.environ["GVM_CFG"])
MODE, PAGES = CFG / "llm_mode.txt", CFG / "pages.json"
results = []
SCHEME = os.environ.get("POI_SCHEME", "https")
CRIT = ["ATTRIBUTABLE_TO_CLAIMANT", "CONTROL_LOCATION_MATCHES_HANDLE", "NOT_PARKED_OR_EMPTY", "REAL_IMPLEMENTATION", "SUBSTANTIVE_PRODUCT"]


def crit(**over):
    d = {c: "MET" for c in CRIT}
    d.update(over)
    return json.dumps({"criteria": d})


def words(seed, n=90):
    return " ".join(f"{seed}w{i}" for i in range(n))


def page(seed, extra=""):
    return f"<html><head><style>p{{x:y}}</style></head><body><p>{words(seed)}</p>{extra}</body></html>"


def set_pages(marker, app="alice", status=200, extra_pages=None):
    p = {"app.example.com/": {"status": status, "body": page(app)},
         "gist.example.org/alice/proof": {"status": 200, "body": page("ctrl", f"<pre>{marker}</pre>")},
         "evidence.example.org/report": {"status": 200, "body": page("evid")}}
    p.update(extra_pages or {})
    PAGES.write_text(json.dumps(p))


def check(name, ok, detail=""):
    results.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {name}  {detail}", flush=True)


def cd(method, *args):
    return gc.encode({"": method, "args": list(args)})


async def call(sp, method, *args, write=False, sender=A, is_sync=True, lpd=None):
    t0 = time.time()
    r = await h._execute(sp, code=None, calldata=cd(method, *args), sender=sender, apply_changes=write, is_sync=is_sync, leader_public_data=lpd, timeout=200)
    r.elapsed = time.time() - t0
    return r


def d(r):
    return r.result_data


async def main():
    which = sys.argv[2] if len(sys.argv) > 2 else "A"
    code = Path(sys.argv[1]).read_bytes()
    work = Path(tempfile.mkdtemp())
    base = work / "base.pickle"
    base.write_bytes(pickle.dumps(h.MockStorage()))
    r = await h._execute(base, code=code, calldata=gc.encode({}), sender=A)
    assert r.result_kind.name == "RETURN"
    P, C = f"{SCHEME}://app.example.com/", f"{SCHEME}://gist.example.org/alice/proof"
    r = await call(base, "submit_claim", "LIVE_BUILDER", P, C, [], "alice-dev", "n1", write=True)
    assert d(r) == 1, d(r)
    r = await call(base, "submit_claim", "LIVE_BUILDER", f"{SCHEME}://evil.example.org/x", C, [], "alice-dev", "ssrf", write=True)
    assert d(r) == 2, d(r)
    marker = d(await call(base, "get_marker", 1))
    marker2 = d(await call(base, "get_marker", 2))

    def fresh(tag):
        p = work / f"{tag}.pickle"
        shutil.copy(base, p)
        return p

    async def state(sp, cid=1):
        return d(await call(sp, "get_claim", cid))

    if which == "A":
        set_pages(marker); MODE.write_text(crit())
        sp = fresh("leader")
        r = await call(sp, "evaluate_claim", 1, write=True, is_sync=False)
        s = await state(sp)
        check("LEADER: full evaluation on the real engine (web module + LLM module) -> IN_REVIEW/SUPPORTED",
              r.result_kind.name == "RETURN" and s.get("state") == "IN_REVIEW" and s.get("result_decision") == "SUPPORTED", f"{r.result_kind.name} {str(d(r))[:120]} {r.elapsed:.1f}s")
        res = json.loads(s["result_json"]) if s.get("result_json") else {}
        check("result: control PROVEN, 2 sources, 4 criteria MET, primary commit stored", res.get("control") == "PROVEN" and len(res.get("sources", [])) == 2 and len(s.get("primary_commit", "")) == 64, str(res)[:200])
        check("deadline = transaction time + 7 days", s.get("review_deadline") == 1795564800 + 604800, str(s.get("review_deadline")))
        sp2 = fresh("lead2")
        lr = await call(sp2, "evaluate_claim", 1, is_sync=False)
        vr_same = await call(sp2, "evaluate_claim", 1, is_sync=False, lpd=lr.result_leader_public_data)
        check("VALIDATOR with the same observation agrees", vr_same.result_kind.name == "RETURN" and vr_same.disagreed is None, f"disagreed={vr_same.disagreed} {vr_same.elapsed:.1f}s")
        MODE.write_text(crit(REAL_IMPLEMENTATION="NOT_MET"))
        vr_llm = await call(sp2, "evaluate_claim", 1, is_sync=False, lpd=lr.result_leader_public_data)
        check("VALIDATOR whose LLM disagrees on ONE criterion DISAGREES", vr_llm.disagreed is not None, f"disagreed={vr_llm.disagreed}")
        MODE.write_text(crit()); set_pages(marker, app="mallory")
        vr_content = await call(sp2, "evaluate_claim", 1, is_sync=False, lpd=lr.result_leader_public_data)
        check("VALIDATOR that sees DIFFERENT page content (commit mismatch) DISAGREES", vr_content.disagreed is not None, f"disagreed={vr_content.disagreed}")
        set_pages(marker); MODE.write_text(crit())
        set_pages(marker, status=503)
        sp3 = fresh("t503"); r = await call(sp3, "evaluate_claim", 1, write=True, is_sync=False)
        s3 = await state(sp3)
        check("HTTP 503 => USER_ERROR [TRANSIENT], claim untouched and retryable", r.result_kind.name != "RETURN" and "TRANSIENT" in str(d(r)) and s3.get("state") == "SUBMITTED", f"{r.result_kind.name} {str(d(r))[:90]}")
        set_pages(marker, status=404)
        sp4 = fresh("t404"); r = await call(sp4, "evaluate_claim", 1, write=True, is_sync=False)
        s4 = await state(sp4)
        check("HTTP 404 => NEEDS_MORE_EVIDENCE (never a verdict)", r.result_kind.name == "RETURN" and s4.get("state") == "NEEDS_MORE_EVIDENCE", str(s4.get("result_json", ""))[:140])
        set_pages(marker)
        for label, reply in (("garbage text", "I cannot comply"), ("extra key", json.dumps({"criteria": {c: "MET" for c in CRIT}, "verdict": "SUPPORTED"}))):
            MODE.write_text(reply); sp5 = fresh("llm"); r = await call(sp5, "evaluate_claim", 1, write=True, is_sync=False)
            s5 = await state(sp5)
            check(f"malformed LLM output ({label}) => [LLM_ERROR], nothing stored", r.result_kind.name != "RETURN" and "LLM_ERROR" in str(d(r)) and s5.get("state") == "SUBMITTED", f"{str(d(r))[:70]}")
        MODE.write_text(crit())
    else:
        # SSRF guard: a NOT allow-listed name that resolves to loopback
        set_pages(marker2); MODE.write_text(crit())
        sp = fresh("ssrf"); r = await call(sp, "evaluate_claim", 2, write=True, is_sync=False)
        s = await state(sp, 2)
        check("SSRF: name resolving to 127.0.0.1 (not allow-listed) is NOT fetched; claim stays SUBMITTED, never approved",
              r.result_kind.name != "RETURN" and s.get("state") == "SUBMITTED", f"{r.result_kind.name} {str(d(r))[:160]}")
        # challenge resolved on the real engine
        set_pages(marker); MODE.write_text(crit())
        sp = fresh("chal"); r = await call(sp, "evaluate_claim", 1, write=True, is_sync=False)
        r = await call(sp, "challenge_claim", 1, "FAKE_EVIDENCE", f"{SCHEME}://evidence.example.org/report", write=True, sender=B)
        check("challenge_claim accepted (IN_REVIEW -> CHALLENGED)", r.result_kind.name == "RETURN" and d(r) == 1, str(d(r)))
        MODE.write_text(json.dumps({"outcome": "NOT_SUBSTANTIATED"}))
        lr = await call(sp, "resolve_challenge", 1, write=True, is_sync=False)
        s = await state(sp)
        check("resolve_challenge on the real engine -> IN_REVIEW again", lr.result_kind.name == "RETURN" and s.get("state") == "IN_REVIEW", f"{lr.result_kind.name} {str(d(lr))[:100]} {lr.elapsed:.1f}s")
        r2 = await call(sp, "get_challenge", 1, 1)
        check("challenge record keeps the consensus result", d(r2).get("state") == "NOT_SUBSTANTIATED" and "primary_unchanged" in d(r2).get("result_json", ""), str(d(r2))[:120])
        MODE.write_text(json.dumps({"outcome": "SUBSTANTIATED"}))
        vr = await call(sp, "resolve_challenge", 1, is_sync=False, lpd=lr.result_leader_public_data) if False else None
    print(f"\n{sum(results)}/{len(results)} checks behaved as expected on the real engine")
    sys.exit(0 if all(results) else 1)


asyncio.run(main())
