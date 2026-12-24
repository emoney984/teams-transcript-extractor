"""Fail if files contain emails, tenant details or other private identifiers.

Usage: python scripts/check_private.py [--staged]

Checks all non-ignored files, or only staged content with --staged. Looks inside
zip-based files too. Add your own terms, one per line, to private-terms.txt
(ignored by Git).
"""
import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GUID = r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"
PATTERNS = {
    "email address": r"[\w.+-]+@(?!example\.com\b)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b",
    "tenant ID": r'"tenantId"\s*:\s*"[^"]+"|(?i:tenant)\W{0,5}' + GUID,
    "user ID": r'"lastModifiedBy"\s*:\s*"[^"]+"|"creator"\s*:\s*\{',
    "environment name": r'"sourceEnvironment"\s*:\s*"[^"]+"',
    "calendar ID": r"AAMk[A-Za-z0-9+/=_-]{40,}",
    "drive ID": r"b![A-Za-z0-9_-]{40,}",
    "drive item ID": r"\b01[A-Z2-7]{32}\b",
    "connection name": r'"connectionName"\s*:\s*"[^"]*[0-9a-f]{32}"',
}


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def file_list(staged):
    if staged:
        out = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    else:
        out = git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
    return [n for n in out.decode("utf-8").split("\0") if n]


def scan(name, data, terms):
    found = []
    if data[:4] == b"PK\x03\x04":
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for member in archive.namelist():
                found += scan(f"{name} > {member}", archive.read(member), terms)
        return found
    text = data.decode("utf-8", errors="replace")
    for number, line in enumerate(text.splitlines(), 1):
        found += [(name, number, label) for label, rx in PATTERNS.items() if re.search(rx, line)]
        found += [(name, number, "private term") for t in terms if t in line.lower()]
    found += [(name, 0, "private term in file name") for t in terms if t in name.lower()]
    return found


def main():
    staged = "--staged" in sys.argv[1:]
    terms_file = ROOT / "private-terms.txt"
    terms = []
    if terms_file.exists():
        lines = terms_file.read_text(encoding="utf-8").splitlines()
        terms = [t.strip().lower() for t in lines if t.strip() and not t.startswith("#")]
    found = []
    names = file_list(staged)
    for name in names:
        if staged:
            data = git("show", ":" + name)
        elif (ROOT / name).is_file():
            data = (ROOT / name).read_bytes()
        else:
            continue
        found += scan(name, data, terms)
    for name, line, label in found:
        print(f"BLOCKED {name}:{line} {label}")
    if found:
        sys.exit(1)
    print(f"OK: {len(names)} files checked, {len(terms)} private terms loaded")


if __name__ == "__main__":
    main()
