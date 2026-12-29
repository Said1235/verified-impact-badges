"""Test-only build for the REAL web module (which only trusts its bundled TLS roots, so a local https server cannot be used):
the production contract with exactly five URL-scheme constants switched from https/443 to http/80. Everything else is byte-identical."""
import sys
from pathlib import Path
src = Path(sys.argv[1]).read_text()
SUBS = [
    ('if url[:8].lower() != "https://":', 'if url[:7].lower() != "http://":'),
    ('rest = url[8:]', 'rest = url[7:]'),
    ('out = "https://" + _canon_host(authority) + _canon_path(path)', 'out = "http://" + _canon_host(authority) + _canon_path(path)'),
    ('rest = canon[8:]', 'rest = canon[7:]'),
    ('if authority[c + 1:] != "443":', 'if authority[c + 1:] != "80":'),
    ('GITHUB_PREFIX = "https://github.com/"', 'GITHUB_PREFIX = "http://github.com/"'),
    ('return (kind, "https://api.github.com/users/" + who)', 'return (kind, "http://api.github.com/users/" + who)'),
    ('repo_api = "https://api.github.com/repos/" + parts[0] + "/" + parts[1]', 'repo_api = "http://api.github.com/repos/" + parts[0] + "/" + parts[1]'),
    ('_fetch("https://raw.githubusercontent.com/"', '_fetch("http://raw.githubusercontent.com/"'),
]
for old, new in SUBS:
    assert src.count(old) == 1, old
    src = src.replace(old, new)
Path(sys.argv[2]).write_text(src)
print("wrote", sys.argv[2], len(SUBS), "substitutions")
