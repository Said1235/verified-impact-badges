"""Real-engine end-to-end scenarios for contract 2.0.0 on the http TEST build (real executor, real web module, real LLM module with a
scripted provider, local HTTP server standing in for the sites, including api.github.com). Usage: poi_eval_check.py BUILD [A|B]"""
import asyncio, json, os, pickle, shutil, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gvm_harness as h
from origin import calldata as gc
from origin.calldata import Address

A, B = Address("0x" + "11" * 20), Address("0x" + "22" * 20)
CFG = Path(os.environ["GVM_CFG"]); MODE, PAGES = CFG / "llm_mode.txt", CFG / "pages.json"
results = []
LB = ["ATTRIBUTABLE_TO_CLAIMANT", "NOT_PARKED_OR_EMPTY", "REAL_IMPLEMENTATION", "SUBSTANTIVE_PRODUCT"]
OSS = ["ACCEPTED_OR_MERGED", "ATTRIBUTABLE_TO_CLAIMANT", "CONTRIBUTION_IDENTIFIABLE", "SUBSTANTIVE_CHANGE"]
REPO, PR = "http://github.com/alice-dev/widget", "http://github.com/acme/widget/pull/7"


def crit(ids, **over):
    return json.dumps({"criteria": {**{c: "MET" for c in ids}, **over}})


def words(seed, n=90):
    return " ".join(f"{seed}w{i}" for i in range(n))


def set_pages(marker, bio=None, readme_extra="", repo_authors=None, pr_authors=("alice-dev", "alice-dev"), status=200):
    def j(obj, st=200):
        return {"status": st, "ctype": "application/json", "body": json.dumps(obj)}
    def commits(names):
        return [{"author": {"login": n}} for n in names]
    PAGES.write_text(json.dumps({
        "api.github.com/users/alice-dev": j({"login": "alice-dev", "type": "User", "bio": "dev " + marker if bio is None else bio}, status),
        "api.github.com/repos/alice-dev/widget": j({"fork": False, "private": False, "has_pages": True, "owner": {"login": "alice-dev"}, "description": "parser"}),
        "api.github.com/repos/alice-dev/widget/commits?per_page=30": j(commits(repo_authors or ["alice-dev"] * 5)),
        "raw.githubusercontent.com/alice-dev/widget/HEAD/README.md": {"status": 200, "ctype": "text/plain", "body": "# widget " + words("alice") + " " + readme_extra},
        "api.github.com/repos/acme/widget/pulls/7": j({"merged": True, "commits": len(pr_authors), "title": "Add parser", "body": words("pr", 40), "user": {"login": "alice-dev"},
            "additions": 400, "deletions": 9, "changed_files": 7, "base": {"repo": {"full_name": "acme/widget", "private": False, "owner": {"login": "acme"}}}}),
        "api.github.com/repos/acme/widget/pulls/7/commits?per_page=50": j(commits(pr_authors)),
        "evidence.example.org/report": {"status": 200, "body": "<p>" + words("evid") + "</p>"}}))


def check(name, ok, detail=""):
    results.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {name}  {detail}", flush=True)


async def call(sp, method, *args, write=False, sender=A, is_sync=True, lpd=None):
    r = await h._execute(sp, code=None, calldata=gc.encode({"": method, "args": list(args)}), sender=sender, apply_changes=write,
                         is_sync=is_sync, leader_public_data=lpd, timeout=150)
    return r


def d(r):
    return r.result_data


async def main():
    which = sys.argv[2] if len(sys.argv) > 2 else "A"
    code = Path(sys.argv[1]).read_bytes()
    work = Path(tempfile.mkdtemp()); base = work / "base.pickle"
    base.write_bytes(pickle.dumps(h.MockStorage()))
    assert (await h._execute(base, code=code, calldata=gc.encode({}), sender=A)).result_kind.name == "RETURN"
    assert d(await call(base, "submit_claim", "LIVE_BUILDER", REPO, "alice-dev", "n1", write=True)) == 1
    assert d(await call(base, "submit_claim", "OPEN_SOURCE_CONTRIBUTOR", PR, "alice-dev", "n2", write=True)) == 2
    m1, m2 = d(await call(base, "get_marker", 1)), d(await call(base, "get_marker", 2))

    def fresh(tag):
        p = work / f"{tag}.pickle"; shutil.copy(base, p); return p

    async def run(tag, cid):
        sp = fresh(tag)
        r = await call(sp, "evaluate_claim", cid, write=True, is_sync=False)
        s = d(await call(sp, "get_claim", cid))
        res = json.loads(s["result_json"]) if s.get("result_json") else {}
        return r, s.get("state"), res.get("control"), (res.get("sources") or [{}])[0].get("status"), res.get("criteria")

    if which == "A":
        MODE.write_text(crit(LB))
        set_pages(m1, bio="no marker", readme_extra=m1)
        _, st, ctl, _, cr = await run("attack", 1)
        check("REVIEWER ATTACK: marker in page content, not in the owner's bio; model says MET -> not approved", st == "NEEDS_MORE_EVIDENCE" and ctl == "NOT_FOUND" and cr == [], f"{st} {ctl}")
        r = await call(base, "submit_claim", "LIVE_BUILDER", "http://mallory.example.com/redirect", "alice-dev", "x", write=True)
        check("caller-chosen website (the 2.0.0 redirect bypass) is refused at submission", "UNSUPPORTED_EVIDENCE" in str(d(r)), str(d(r))[:60])
        set_pages(m1)
        _, st, ctl, p, _ = await run("repo", 1)
        check("honest repository: bio marker + owned + authored + pages -> IN_REVIEW", st == "IN_REVIEW" and ctl == "PROVEN" and p == "OK", f"{st} {p}")
        sp = fresh("val")
        lr = await call(sp, "evaluate_claim", 1, is_sync=False)
        same = await call(sp, "evaluate_claim", 1, is_sync=False, lpd=lr.result_leader_public_data)
        check("VALIDATOR with the same observation agrees", same.result_kind.name == "RETURN" and same.disagreed is None, f"disagreed={same.disagreed}")
        set_pages(m1, bio="marker removed")
        diff = await call(sp, "evaluate_claim", 1, is_sync=False, lpd=lr.result_leader_public_data)
        check("VALIDATOR that does not see the marker DISAGREES", diff.disagreed is not None, f"disagreed={diff.disagreed}")
        set_pages(m1, repo_authors=["real-author"] * 9 + ["alice-dev"])
        _, st, _, p, cr = await run("copy", 1)
        check("repository carrying another author's history -> NOT_AUTHORED", st == "NEEDS_MORE_EVIDENCE" and p == "NOT_AUTHORED" and cr == [], f"{st} {p}")
        MODE.write_text(crit(OSS)); set_pages(m2)
        _, st, ctl, p, _ = await run("pr", 2)
        check("honest merged pull request -> IN_REVIEW", st == "IN_REVIEW" and ctl == "PROVEN", f"{st} {p}")
        set_pages(m2, pr_authors=("alice-dev", "real-author"))
        _, st, _, p, cr = await run("pr_other", 2)
        check("pull request containing someone else's commit -> NOT_AUTHORED", st == "NEEDS_MORE_EVIDENCE" and p == "NOT_AUTHORED" and cr == [], f"{st} {p}")
        set_pages(m2, status=403)
        r, st, _, _, _ = await run("limit", 2)
        check("GitHub 403 rate limit -> [TRANSIENT], claim untouched", "TRANSIENT" in str(d(r)) and st == "SUBMITTED", str(d(r))[:60])
        set_pages(m2); MODE.write_text("I cannot comply")
        r, st, _, _, _ = await run("llm", 2)
        check("malformed model output -> [LLM_ERROR], nothing stored", "LLM_ERROR" in str(d(r)) and st == "SUBMITTED", str(d(r))[:60])
    else:
        set_pages(m1); MODE.write_text(crit(LB))
        sp = fresh("chal")
        await call(sp, "evaluate_claim", 1, write=True, is_sync=False)
        r = await call(sp, "challenge_claim", 1, "FAKE_EVIDENCE", "http://evidence.example.org/report", write=True, sender=B)
        check("challenge_claim accepted", d(r) == 1, str(d(r))[:60])
        MODE.write_text(json.dumps({"outcome": "NOT_SUBSTANTIATED"}))
        r = await call(sp, "resolve_challenge", 1, write=True, is_sync=False)
        s = d(await call(sp, "get_claim", 1))
        check("resolve_challenge -> IN_REVIEW", r.result_kind.name == "RETURN" and s.get("state") == "IN_REVIEW", str(d(r))[:60])
        await call(sp, "challenge_claim", 1, "PLAGIARISM", "http://evil.example.org/x", write=True, sender=Address("0x" + "33" * 20))
        r = await call(sp, "resolve_challenge", 1, write=True, is_sync=False)
        s = d(await call(sp, "get_claim", 1))
        check("SSRF: challenge URL resolving to loopback (not allow-listed) is not fetched", "TRANSIENT" in str(d(r)) and s.get("state") == "CHALLENGED", str(d(r))[:60])
    print(f"\n{sum(results)}/{len(results)} checks behaved as expected on the real engine")


asyncio.run(main())
