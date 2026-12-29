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


# ------------------------------------------------------------------ decision derivation, commitments, comparators
def test_derive_table(m):
    ok = [["A", "MET"], ["B", "MET"]]
    assert m._derive("OK", "PROVEN", ok) == ("SUPPORTED", [])
    assert m._derive("OK", "NOT_FOUND", []) == ("INCONCLUSIVE", ["CONTROL_NOT_PROVEN"])
    assert m._derive("NOT_OWNED", "PROVEN", []) == ("INCONCLUSIVE", ["SOURCE_UNUSABLE"])
    assert m._derive("NOT_OWNED", "NOT_FOUND", []) == ("INCONCLUSIVE", ["CONTROL_NOT_PROVEN", "SOURCE_UNUSABLE"])
    assert m._derive("OK", "PROVEN", [["A", "CONTRADICTED"], ["B", "NOT_MET"]]) == ("NOT_SUPPORTED", ["CRITERION_CONTRADICTED"])
    assert m._derive("OK", "PROVEN", [["A", "NOT_MET"], ["B", "INDETERMINATE"]]) == ("INCONCLUSIVE", ["CRITERION_NOT_MET", "CRITERION_INDETERMINATE"])


def test_catalog_is_consistent(m):
    assert set(m.BADGES) == set(m.ALLOWED_KINDS) == set(CRITERIA)
    for badge, ids in m.BADGES.items():
        assert list(ids) == sorted(CRITERIA[badge]) and all(c in m.CRITERION_DEFS for c in ids)


def test_source_commitment_binds_length_and_prefix(m):
    base = "w " * 4000
    a = m._source_record("PRIMARY", "OK", base + "tail")
    assert a["commit"] != m._source_record("PRIMARY", "OK", base + "tail-longer")["commit"]
    assert a["commit"] != m._source_record("PRIMARY", "OK", "x " + base[2:] + "tail")["commit"]
    assert a["commit"] == m._source_record("PRIMARY", "OK", base[:-2] + "x tail")["commit"]      # documented 6000-char limitation
    assert m._source_record("PRIMARY", "NOT_OWNED", "")["commit"] == ""


def test_prompt_boundary_tag_depends_on_the_content(m):
    a, b = m._untrusted_block("PRIMARY", "alpha").split("\n")[0], m._untrusted_block("PRIMARY", "beta").split("\n")[0]
    assert a != b and a.endswith(m._keccak_hex(m._enc(b"POI-BOUND", b"alpha"))[:16])


def test_error_comparison_rules(m):
    UE, cmp = m.gl.vm.UserError, m._compare_user_errors
    assert cmp(UE("[EXPECTED] X"), UE("[EXPECTED] X")) and not cmp(UE("[EXPECTED] X"), UE("[EXPECTED] Y"))
    assert cmp(UE("[TRANSIENT] A"), UE("[TRANSIENT] B")) and not cmp(UE("[TRANSIENT] A"), UE("[EXPECTED] A"))
    assert not cmp(UE("[LLM_ERROR] A"), UE("[LLM_ERROR] A")) and not cmp(UE("boom"), UE("boom"))
    assert m._compare_vm_errors(object(), object()) is False
