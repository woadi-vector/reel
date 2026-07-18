"""
One-command runner: loads .env (tolerant of `set KEY=val`, quotes, comments,
blank lines), then runs a module or command.

Usage from the project root:
    python runreel.py examples.run_scene
    python runreel.py examples.test_one_still
    python runreel.py examples.test_breakdown
"""

import os
import runpy
import sys
from pathlib import Path


def load_env(path=".env"):
    p = Path(path)
    if not p.exists():
        print(f"[runreel] no {path} found next to this script.")
        return 0
    n = 0
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.lower().startswith("set "):   # tolerate old `set KEY=val` format
            line = line[4:].strip()
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key:
            os.environ[key] = val
            n += 1
    print(f"[runreel] loaded {n} vars from {path}")
    return n


def main():
    load_env()
    if len(sys.argv) < 2:
        print("usage: python runreel.py <module.path>  (e.g. examples.run_scene)")
        sys.exit(1)
    module = sys.argv[1]
    sys.argv = sys.argv[1:]          # hand remaining args to the module
    runpy.run_module(module, run_name="__main__")


if __name__ == "__main__":
    main()
