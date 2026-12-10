"""Generate or verify the tracked application integrity manifest."""
import argparse
import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "SHA256SUMS"

def manifest():
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    roots = {"Dockerfile", "docker-compose.yml", "compose.dev.yml", "pyproject.toml", "main.py", ".dockerignore", "tools/checksums.py"}
    paths = sorted(p for p in tracked if p.startswith("src/") or p in roots)
    return "".join(f"{hashlib.sha256((ROOT / p).read_bytes()).hexdigest()}  {p}\n" for p in paths)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    expected = manifest()
    if args.check:
        if not MANIFEST.exists() or MANIFEST.read_text() != expected:
            raise SystemExit("SHA256SUMS missing, stale or mismatched")
        print("SHA256SUMS verified")
    else:
        MANIFEST.write_text(expected)
