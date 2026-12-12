"""Run checks, benchmarks or independent challenges for standalone labs."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT / "labs"


def catalog():
    data = json.loads((LABS / "catalog.json").read_text(encoding="utf-8"))
    for name, info in data.items():
        if not name.isidentifier() or not name.isascii():
            raise ValueError(f"invalid lab name {name!r}")
        for file in ("check.py", "bench.py", "README.md"):
            if not (LABS / name / file).is_file():
                raise FileNotFoundError(f"{name}/{file}")
        if (LABS / name / "challenge.py").is_file() != (LABS / name / "CHALLENGE.md").is_file():
            raise ValueError(f"incomplete challenge for {name}")
        for key in ("check", "bench", "challenge"):
            args = info.get(key, [])
            if not isinstance(args, list) or not all(isinstance(x, str) for x in args):
                raise ValueError(f"invalid {name} {key} arguments")
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("list", "check", "bench", "challenge"))
    parser.add_argument("names", nargs="*", help="lab names (default all offering the action)")
    parser.add_argument("--portable", action="store_true",
                        help="omit experiments that require a native toolchain")
    parser.add_argument("--timeout", type=int, default=300, help="seconds per lab")
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    index = catalog()
    names = list(dict.fromkeys(args.names)) or sorted(index)
    unknown = sorted(set(names) - set(index))
    if unknown:
        parser.error("Unknown labs " + ", ".join(unknown))
    if args.action == "challenge":
        missing = [name for name in names if not (LABS / name / "challenge.py").is_file()]
        if args.names and missing:
            parser.error("No challenge for " + ", ".join(missing))
        names = [name for name in names if name not in missing]
        if not names:
            parser.error("No challenges available")
    if args.portable:
        excluded = [name for name in names if index[name].get("native")]
        if excluded:
            print("Native experiments omitted by --portable: " + ", ".join(excluded), file=sys.stderr)
        names = [name for name in names if name not in excluded]
        if not names:
            parser.error("No portable labs selected")
    if args.action == "list":
        for name in names:
            print(f"{name:18} {index[name]['description']} ({index[name]['requires']})")
        return 0
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONOPTIMIZE", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    failed = []
    for name in names:
        extra = index[name].get(args.action, [])
        cmd = [sys.executable, "-B", args.action + ".py", *extra]
        print(f"\n[{name}] python " + " ".join(cmd[2:]), flush=True)
        start = time.monotonic()
        try:
            status = subprocess.run(
                cmd, env=env, cwd=LABS / name, timeout=args.timeout, check=False
            ).returncode
        except subprocess.TimeoutExpired:
            print(f"{name} exceeded {args.timeout} seconds", file=sys.stderr)
            status = 124
        if status:
            failed.append(name)
        label = "FAIL" if status else "PASS"
        print(f"[{name}] {label} in {time.monotonic() - start:.2f}s", flush=True)
    print(f"\n{len(names)-len(failed)} of {len(names)} labs passed")
    if failed:
        print("Failures in " + ", ".join(failed), file=sys.stderr)
    return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
