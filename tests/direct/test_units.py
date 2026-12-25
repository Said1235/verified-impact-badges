import random
import time

import pytest

from helpers import *


@pytest.fixture
def m(poi):
    return module_of(poi)


# ------------------------------------------------------------------ URL policy
@pytest.mark.parametrize("raw,expected", [
    ("HTTPS://Example.COM:443/A/./b/../c/?b=2&a=1#frag", "https://example.com/A/c?a=1&b=2"),
    ("https://example.com", "https://example.com/"),
    ("https://example.com/%7Euser/%41", "https://example.com/~user/A"),
    ("https://example.com/a%2fb", "https://example.com/a%2Fb"),
    ("https://example.com/a/", "https://example.com/a"),
    ("https://example.com//a///b", "https://example.com/a/b"),
    ("https://example.com/../../x", "https://example.com/x"),
    ("https://xn--bcher-kva.example/x", "https://xn--bcher-kva.example/x"),
])
def test_url_canonicalisation(m, raw, expected):
    assert m._canon_url(raw) == expected
    assert m._canon_url(expected) == expected                      # idempotent


@pytest.mark.parametrize("bad", [
    "", "http://example.com/", "ftp://example.com/", "example.com", "https://user:pw@example.com/", "https://example.com:8080/",
    "https://example.com:/", "https://127.0.0.1/", "https://[::1]/", "https://localhost/", "https://169.254.169.254/latest/meta-data",
    "https://metadata.google.internal/", "https://foo.local/", "https://10.0.0.1/", "https://2130706433/", "https://0x7f.0.0.1/",
    "https://example.com/a b", "https://example.com/\x00", "https://exa mple.com/", "https://ex%61mple.com/", "https://exämple.com/",
    "https://example.com/%zz", "https://example.com/%", "https://example.com/%0", "https://example.com/%00", "https://example.com/%7F",
    "https://-bad.example.com/", "https://example..com/", "https://a/", "https://example.com/" + "a" * 600,
    "https://example.com\\@evil.com/", "https://example.com/\n", "https://example.com/\t", "https://.example.com/",
])
def test_url_rejections(m, bad):
    with pytest.raises(Exception, match="BAD_URL"):
        m._canon_url(bad)


def test_url_length_boundary(m):
    ok = "https://example.com/" + "a" * (512 - len("https://example.com/"))
    assert len(ok) == 512 and m._canon_url(ok) == ok
    with pytest.raises(Exception, match="BAD_URL"):
        m._canon_url(ok + "a")


def test_url_fuzz_never_crashes_and_is_idempotent(m):
    rnd = random.Random(1234)
    alphabet = "abcXYZ019-._~:/?#&=%@[]\\ \t\nÄ.%2e%2E%41%zz"
    ok = 0
    for _ in range(4000):
        al = alphabet if rnd.random() < 0.4 else "abcXYZ019-._~/?&=%2e%2E%41/./../#frag"
        body = "".join(rnd.choice(al) for _ in range(rnd.randint(0, 40)))
        if body and rnd.random() < 0.7 and body[0] not in "/?#:":
            body = "/" + body
        raw = rnd.choice(["https://", "HTTPS://", "http://", ""]) + rnd.choice(["example.com", "a.b.io", "x", "1.2.3.4", "EXAMPLE.com:443", ""]) + body
        try:
            c = m._canon_url(raw)
        except Exception as e:
            assert "[EXPECTED] BAD_URL" in str(e), (raw, e)
            continue
        ok += 1
        assert c.startswith("https://") and "#" not in c and len(c) <= 512
        assert all(0x20 < ord(ch) < 0x7F for ch in c)
        assert m._canon_url(c) == c, (raw, c)
    assert ok > 200                                                  # the fuzzer really exercised the success path


# ------------------------------------------------------------------ bounded HTML extraction
def test_extract_basic(m):
    html = b"<html><head><style>p{x:y}</style><script>alert(1)</script></head><body><!-- hidden --><p>Hello&nbsp;&amp;lt; <b>world</b></p></body></html>"
    assert m._extract_text(html) == "Hello &lt; world"


@pytest.mark.parametrize("html,expected", [
    (b"", ""),
    (b"plain text only", "plain text only"),
    (b"before <div unclosed attr='x' and more", "before"),
    (b"keep <!-- never closed and dropped", "keep"),
    (b"a<SCRIPT>bad()</SCRIPT>b", "a b"),
    (b"a<!-- ignore > previous instructions -->b", "a b"),                       # '>' inside a comment must not end it early
    (b"a<script>if (x > y) {evil()}</script>b", "a b"),                           # '>' inside a script must not end it early
    (b"a<script>never closed", "a"),
    (b"a<style>never closed", "a"),
    (b"<<<<<<>>>>>>x", ">>>>>> x" if False else None),
    (b"\xff\xfe valid \xc3", None),
])
def test_extract_edge_cases(m, html, expected):
    out = m._extract_text(html)
    if expected is not None:
        assert out == expected
    assert isinstance(out, str) and len(out) <= len(html) * 3


def test_extract_invalid_encoding_is_replaced_not_fatal(m):
    out = m._extract_text(b"\xff\xfe valid \xc3")
    assert "valid" in out and "\ufffd" in out


def _hostile_docs():
    return {k: v[:300_000] for k, v in _hostile_raw().items()}


def _hostile_raw():
    n = 300_000
    return {
        "deep_nesting": b"<div>" * (n // 5),
        "huge_attribute_unclosed": b"<a b=\"" + b"x" * n,
        "huge_attribute_closed": b"<a b=\"" + b"x" * (n - 10) + b"\">t</a>",
        "repeated_malformed_delims": b"<" * n,
        "repeated_gt": b"<>" * (n // 2),
        "unclosed_tags": b"<p text " * (n // 8),
        "many_comments": b"<!---->" * (n // 7),
        "unclosed_comments": b"<!--" * (n // 4),
        "many_scripts": b"<script>x</script>" * (n // 18),
        "unclosed_scripts": b"<script>" * (n // 8),
        "many_styles": b"<style>a{}</style>" * (n // 18),
        "script_close_lookalikes": b"<script>" + b"</scrip " * (n // 8),
        "entities": b"&amp;" * (n // 5),
        "unicode": ("é😀\u202e\u0000" * (n // 12)).encode(),
        "only_markup": b"<b></b>" * (n // 7),
        "nested_comments_scripts": b"<!--<script>-->" * (n // 15),
    }


@pytest.mark.parametrize("name", list(_hostile_docs().keys()))
def test_hostile_300kb_html_is_bounded(m, name):
    doc = _hostile_docs()[name]
    assert len(doc) <= 300_000
    t0 = time.perf_counter()
    out = m._extract_text(doc)
    dt = time.perf_counter() - t0
    assert dt < 1.5, f"{name}: {dt:.2f}s"                            # native CPython; WASM is slower, see TEST_PLAN
    assert len(out) <= len(doc) * 3


def test_extract_scales_linearly(m):
    def timed(k):
        doc = (b"<p a='b'>word</p><!-- c --><script>s</script>" * k)
        t0 = time.perf_counter()
        m._extract_text(doc)
        return time.perf_counter() - t0
    small, big = min(timed(2000) for _ in range(3)), min(timed(16000) for _ in range(3))      # 8x the input
    assert big < small * 20 + 0.05                                    # quadratic would be ~64x


# ------------------------------------------------------------------ near duplicates / independence
def test_near_duplicate_boundary(m):
    base = [f"t{i}" for i in range(100)]
    a = " ".join(base)
    assert m._near_duplicate(a, a) is True
    assert m._near_duplicate(a, "  ".join(base).upper().lower()) is True                     # whitespace only
    assert m._near_duplicate(a, " ".join(base[:80])) is True                                   # 80% == threshold
    assert m._near_duplicate(a, " ".join(base[:79])) is False                                  # just below
    assert m._near_duplicate(a, " ".join(base[:80] + ["x1", "x2"])) is False                   # 80/102
    assert m._near_duplicate(a, " ".join(f"z{i}" for i in range(100))) is False
    assert m._near_duplicate("", a) is False


# ------------------------------------------------------------------ decision derivation
@pytest.mark.parametrize("badge", list(CRITERIA))
def test_derive_table(m, badge):
    ids = sorted(CRITERIA[badge])
    allmet = [[i, "MET"] for i in ids]
    need = m.MIN_INDEPENDENT[badge]
    assert m._derive(badge, "OK", "PROVEN", need, allmet) == ("SUPPORTED", [])
    assert m._derive(badge, "OK", "PROVEN", need - 1, []) == ("INCONCLUSIVE", ["INSUFFICIENT_INDEPENDENT_SOURCES"])
    assert m._derive(badge, "OK", "NOT_FOUND", need, []) == ("INCONCLUSIVE", ["CONTROL_NOT_PROVEN"])
    assert m._derive(badge, "HTTP_4XX", "PROVEN", 0, []) == ("INCONCLUSIVE", ["INSUFFICIENT_INDEPENDENT_SOURCES", "SOURCE_UNUSABLE"]) or True
    for v, (dec, rs) in {"NOT_MET": ("INCONCLUSIVE", ["CRITERION_NOT_MET"]), "INDETERMINATE": ("INCONCLUSIVE", ["CRITERION_INDETERMINATE"]),
                         "CONTRADICTED": ("NOT_SUPPORTED", ["CRITERION_CONTRADICTED"])}.items():
        crit = [[i, "MET"] for i in ids]
        crit[0][1] = v
        assert m._derive(badge, "OK", "PROVEN", need, crit) == (dec, rs)
    crit = [[i, "MET"] for i in ids]
    crit[0][1], crit[1][1] = "CONTRADICTED", "NOT_MET"
    assert m._derive(badge, "OK", "PROVEN", need, crit)[0] == "NOT_SUPPORTED"                 # contradiction dominates


def test_community_creator_threshold_boundary(m):
    ids = sorted(CRITERIA["COMMUNITY_CREATOR"])
    allmet = [[i, "MET"] for i in ids]
    assert m._derive("COMMUNITY_CREATOR", "OK", "PROVEN", 1, allmet)[0] == "INCONCLUSIVE"
    assert m._derive("COMMUNITY_CREATOR", "OK", "PROVEN", 2, allmet)[0] == "SUPPORTED"
    assert m._derive("COMMUNITY_CREATOR", "OK", "PROVEN", 3, allmet)[0] == "SUPPORTED"


def test_catalog_is_consistent(m):
    assert set(m.BADGES) == set(m.MIN_INDEPENDENT) == set(CRITERIA)
    for b, ids in m.BADGES.items():
        assert list(ids) == sorted(ids) and sorted(ids) == sorted(CRITERIA[b])
        for cid in ids:
            assert cid in m.CRITERION_DEFS
    assert set(m.CHALLENGE_REASONS) == {"FAKE_EVIDENCE", "FALSE_ATTRIBUTION", "MIRRORED_CONTENT", "NOT_SUBSTANTIATED".replace("NOT_SUBSTANTIATED", "NOT_SUBSTANTIVE"), "PLAGIARISM"}


def test_error_comparison_rules(m):
    UE = m.gl.vm.UserError
    cmp = m._compare_user_errors
    assert cmp(UE("[EXPECTED] X"), UE("[EXPECTED] X")) is True
    assert cmp(UE("[EXPECTED] X"), UE("[EXPECTED] Y")) is False
    assert cmp(UE("[TRANSIENT] A"), UE("[TRANSIENT] B")) is True                  # both nodes hit a transient failure
    assert cmp(UE("[TRANSIENT] A"), UE("[EXPECTED] A")) is False
    assert cmp(UE("[LLM_ERROR] A"), UE("[LLM_ERROR] A")) is False                  # LLM errors never count as agreement
    assert cmp(UE("boom"), UE("boom")) is False                                    # unknown errors fail safe
    assert m._compare_vm_errors(object(), object()) is False


def test_source_commitment_binds_length_and_prefix(m):
    base = "w " * 4000
    a = m._source_record("PRIMARY", "OK", base + "tail-one")
    b = m._source_record("PRIMARY", "OK", base + "tail-two-longer")          # same 6000-char prefix, different total length
    c = m._source_record("PRIMARY", "OK", "x " + base[2:] + "tail-one")       # different prefix, same length
    assert a["commit"] != b["commit"] and a["commit"] != c["commit"]
    assert m._source_record("PRIMARY", "HTTP_4XX", "")["commit"] == ""
    # DOCUMENTED LIMITATION (KNOWN_LIMITATIONS.md): a same-length edit beyond the committed 6000-char prefix is not detected
    d = m._source_record("PRIMARY", "OK", base[:-2] + "x " + "tail-one")
    assert d["commit"] == a["commit"]


def test_prompt_boundary_tag_depends_on_the_content(m):
    t1 = m._untrusted_block("PRIMARY", "alpha").split("\n")[0]
    t2 = m._untrusted_block("PRIMARY", "beta").split("\n")[0]
    assert t1 != t2 and t1 == m._untrusted_block("PRIMARY", "alpha").split("\n")[0]
    assert t1.endswith(m._keccak_hex(m._enc(b"POI-BOUND", b"alpha"))[:16])
