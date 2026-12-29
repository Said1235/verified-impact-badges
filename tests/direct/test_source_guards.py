import ast
import re
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "contracts" / "proof_of_impact_badges.py"
RUNNER = "kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0"
text = SRC.read_text()
tree = ast.parse(text)


def test_header_is_exact_and_nothing_is_glued_to_it():
    lines = text.split("\n")
    assert lines[0] == "# v0.4.0"
    assert lines[1] == '# { "Depends": "py-genlayer:' + RUNNER + '" }'
    assert lines[2] == ""                                                    # blank line: comments may only follow it
    assert "\r" not in text and not text.startswith("\ufeff")


@pytest.mark.parametrize("forbidden", [
    "run_nondet_unsafe", "gl.vm.run_nondet(", "__receive__", "from genlayer import *", "gl.Contract", "@allow_storage", "u256(", "u32(",
    "hashlib", "import random", "import re\n", "float(", "time.time", "datetime.now", "datetime.utcnow", "gl.vm.get_timestamp",
    "salt_nonce", "raise Exception", "raise ValueError", "print(", "eval(", "exec(", "pickle",
])
def test_forbidden_constructs_are_absent(forbidden):
    code = "\n".join(l for l in text.split("\n") if not l.lstrip().startswith("#"))
    if forbidden in ("eval(", "exec("):
        assert not re.search(r"(?<![A-Za-z0-9_])" + re.escape(forbidden), code)
    else:
        assert forbidden not in code


def test_exactly_one_contract_class_and_zero_arg_constructor():
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef) and any("Contract" in ast.unparse(b) for b in n.bases)]
    assert len(classes) == 1
    init = [f for f in classes[0].body if isinstance(f, ast.FunctionDef) and f.name == "__init__"][0]
    assert [a.arg for a in init.args.args] == ["self"] and not init.decorator_list


EXPECTED_WRITES = {"submit_claim", "update_evidence", "evaluate_claim", "challenge_claim", "resolve_challenge", "finalize_claim"}
EXPECTED_VIEWS = {"get_claim", "get_marker", "get_claim_id_by_request", "list_claims_by_claimant", "get_challenge", "get_evidence_version",
                  "get_credential", "get_catalog", "get_limits"}


def _methods():
    cls = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "ProofOfImpactBadges"][0]
    out = {}
    for f in cls.body:
        if isinstance(f, ast.FunctionDef):
            out[f.name] = [ast.unparse(d) for d in f.decorator_list]
    return out


def test_public_surface_is_exactly_the_documented_one():
    m = _methods()
    writes = {n for n, d in m.items() if "gl.public.write" in d}
    views = {n for n, d in m.items() if "gl.public.view" in d}
    assert writes == EXPECTED_WRITES and views == EXPECTED_VIEWS
    assert not any("payable" in x for d in m.values() for x in d)
    for name in m:
        if name not in EXPECTED_WRITES | EXPECTED_VIEWS and name != "__init__":
            assert name.startswith("_") and not m[name]                      # everything else is private and undecorated


def test_no_transfer_admin_upgrade_or_revocation_surface():
    for name in _methods():
        assert not re.search(r"transfer|approve|owner|admin|upgrade|revoke|set_|delete|burn|mint|pause|withdraw|self_destruct", name), name


def test_credentials_are_written_in_exactly_one_place_and_never_updated():
    assert len(re.findall(r"self\.credentials\[[^\]]+\]\s*=", text)) == 1
    fin = [f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and f.name == "finalize_claim"][0]
    assert "self.credentials[claim_id] = Credential(" in ast.unparse(fin)


def test_no_storage_access_inside_nondeterministic_code():
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    for name, fn in funcs.items():
        if name.startswith(("_run_", "_validate_", "_fetch", "_ask", "_check_", "_derive", "_extract", "_near_dup", "_source_record",
                            "_untrusted_block", "_build_")):
            names = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
            assert "self" not in names, name
            assert "gl.storage" not in ast.unparse(fn), name
    for fn in ast.walk(tree):
        if isinstance(fn, ast.FunctionDef) and fn.name in ("leader_fn", "validator_fn"):
            assert "self" not in {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}, fn.name


def test_nondeterministic_apis_only_in_the_three_helpers():
    allowed = {"_get", "_ask"}
    for fn in [n for n in tree.body if isinstance(n, ast.FunctionDef)]:
        if "gl.nondet" in ast.unparse(fn).replace("gl.nondet.NondetException", ""):
            assert fn.name in allowed, fn.name
    for cls in [n for n in tree.body if isinstance(n, ast.ClassDef)]:
        assert "gl.nondet.web" not in ast.unparse(cls) and "exec_prompt" not in ast.unparse(cls)


def test_run_nondet_default_is_the_only_nondet_entry_point_and_gets_both_comparators():
    calls = re.findall(r"gl\.vm\.run_nondet\w*\(", text)
    assert calls == ["gl.vm.run_nondet_default("] * 2
    assert text.count("compare_user_errors=_compare_user_errors, compare_vm_errors=_compare_vm_errors") == 2


def test_caller_cannot_supply_prompt_text():
    for name, dec in _methods().items():
        if name in EXPECTED_WRITES | EXPECTED_VIEWS:
            fn = [f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and f.name == name][0]
            for a in fn.args.args:
                assert "prompt" not in a.arg and "instruction" not in a.arg and "criteria" not in a.arg and "threshold" not in a.arg


def test_no_caller_chosen_evidence_or_proof_location():
    fns = {f.name: f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef)}
    assert [a.arg for a in fns["submit_claim"].args.args] == ["self", "badge", "primary_url", "handle", "nonce"]
    assert [a.arg for a in fns["update_evidence"].args.args] == ["self", "claim_id", "primary_url"]
    assert "well-known" not in ast.unparse(tree) and "DOMAIN" not in ast.unparse(tree)
    proof = ast.unparse(fns["_check_proof"])
    assert "s['marker'] in bio" in proof and "_fetch(" not in proof
