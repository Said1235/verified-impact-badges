"""Generic mutation tester: python tools/mutation_runner.py contracts/X.py tools/mutants_X.py [from to]
A mutants file defines MUTANTS = [(name, old_snippet, new_snippet), ...]. For each, the contract is changed in a COPY
of the project and the direct-mode suite must FAIL (KILLED). SURVIVED means a test is missing (or the mutant is
equivalent: analyse it, never ignore it). Heavy performance-only tests are deselected here (they do not discriminate)."""
import importlib.util, shutil, subprocess, sys, tempfile, time
from pathlib import Path

root = Path(__file__).resolve().parent.parent
contract = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("mutants", sys.argv[2]); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
lo, hi = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, len(mod.MUTANTS))
UNITS_FIRST = ("url", "port", "numeric", "credentials", "http accepted", "suffix", "percent", "dot segments", "query", "fragment",
               "script", "comments kept", "tag names", "entities", "commit", "near", "boundary tag", "json-escaped")
for i, (name, old, new) in list(enumerate(mod.MUTANTS))[lo:hi + 1]:
    t0 = time.time()
    d = Path(tempfile.mkdtemp(prefix="mut_"))
    shutil.copytree(root, d, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".real-engine", "artifacts", ".git"))
    target = d / contract
    src = target.read_text()
    if old not in src:
        print(f"{i:2d} {name}: PATTERN-NOT-FOUND"); continue
    target.write_text(src.replace(old, new, 1))
    units_first = any(k in name.lower() for k in UNITS_FIRST)
    files = ["tests/direct/test_source_guards.py", "tests/direct/test_audit_fixes.py"] + (["tests/direct/test_units.py"] if units_first else []) + \
        ["tests/direct/test_consensus.py", "tests/direct/test_lifecycle.py", "tests/direct/test_flows.py"] + ([] if units_first else ["tests/direct/test_units.py"])
    r = subprocess.run([sys.executable, "-m", "pytest", *files, "-q", "-x", "-p", "no:cacheprovider", "-k", "not test_hostile_300kb and not url_fuzz and not scales_linearly"],
                       cwd=d, capture_output=True, text=True, timeout=300)
    print(f"{i:2d} {name}: {'KILLED' if r.returncode != 0 else 'SURVIVED'} ({time.time() - t0:.0f}s)", flush=True)
    shutil.rmtree(d, ignore_errors=True)
