"""Validate accelerator records and regenerate their reports without measuring.

Run against a trusted checkout. The default works in a full source archive.
Use --history to include two studies that require older local Git objects.
"""
import argparse
import os
from pathlib import Path
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1] / "benchmarks" / "accelerator"
PAIR = ("py313.json", "py315.json")
# Each runner owns its schema, source lock, pairing checks and report format.
# The last field describes how to compare a new report to the published bytes.
STUDIES = {
    ".": ("driver", PAIR, "check"),
    "integers": ("driver", PAIR, "file"),
    "recipes": ("driver", ("admit313.json", "admit315.json", *PAIR), "check"),
    "edits": ("trial", PAIR, "stdout"),
    "edits/next": ("study", PAIR, "stdout"),
    "domains": ("trial", PAIR, "file"),
    "kernels": ("driver", ("dev313.json", "dev315.json",
                           "confirm313.json", "confirm315.json"), "check"),
    "selection": ("driver", PAIR, "file"),
    "locality": ("locality", PAIR, "stdout"),
    "profiles": ("driver", PAIR, "file"),
    "streams": ("driver", PAIR, "file"),
    "baseline": ("driver", PAIR, "file"),
    "startup": ("driver", PAIR, "file"),
    "first": ("driver", ("dev313.json", "dev315.json",
                         "confirm313.json", "confirm315.json"), "check"),
    "imports": ("probe", PAIR, "tables"),
    "first-native": ("driver", PAIR, "file"),
    "first-maps": ("driver", PAIR, "file"),
    "on-demand": ("driver", PAIR, "file"),
    "installed": ("driver", PAIR, "file"),
    "first-bundled": ("driver", PAIR, "file"),
    "stages": ("driver", PAIR, "file"),
    "new-install": ("driver", PAIR, "file"),
    "no-install": ("driver", PAIR, "file"),
    "real-docs": ("driver", PAIR, "check"),
    "lean": ("driver", PAIR, "file"),
    "total": ("driver", ("probes313.json", "probes315.json", "devjobs.json",
                         "dev313.json", "dev315.json", "selection.json", "confirmjobs.json",
                         "confirm313.json", "confirm315.json"), "check"),
    "headings": ("driver", (), "scanner"),
    "heading-cases": ("driver", (), "stress"),
    "native-headings": ("driver", (), "stress"),
    "vault-launch": ("driver", (), "stress"),
    "one-shot": ("driver", (), "stress"),
    "ties": ("driver", (), "stress"),
    "native-ties": ("experiment", (), "stress"),
    "tie-specialists": ("contest", (), "stress"),
    "tie-boundaries": ("boundary", (), "boundary"),
    "frontier": ("driver", (), "stress"),
    "rank-launch": ("driver", (), "stress"),
    "rank-route": ("driver", (), "stress"),
    "rank-width": ("driver", (), "stress"),
    "work-queues": ("audit", (), "boundary"),
    "fresh-process": ("audit", (), "boundary"),
    "tree-join": ("audit", (), "boundary"),
    "cartesian": ("audit", (), "boundary"),
    "expressions": ("audit", (), "boundary"),
    "rank-prefix": ("driver", (), "stress"),
    "dual": ("driver", ("probes313.json", "probes315.json", "dev313.json", "dev315.json",
                        "confirm313.json", "confirm315.json"), "check"),
    "portable-map": ("driver", ("probes313.json", "probes315.json",
                                "dev313.json", "dev315.json",
                                "confirm313.json", "confirm315.json"), "check"),
}
HISTORY = {
    "deferred": ("driver", PAIR, "check"),
    "declared": ("driver", PAIR, "check"),
}


def execute(folder, *args):
    command = [sys.executable, "-I", "-B", "-S", "-X", "utf8", *args]
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="",
               GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1")
    result = run(command, cwd=folder, stdout=PIPE, env=env)
    if result.returncode:
        sys.stderr.buffer.write(result.stdout)
        raise SystemExit(f"Check failed in {folder.name} for {' '.join(args)}")
    return result.stdout


def compare(folder, result, filename="RESULTS.md"):
    expected = (folder / filename).read_bytes()
    if result != expected:
        raise SystemExit(f"Regenerated report differs from {folder / filename}")


def check(name, runner, files, mode):
    folder = ROOT / name
    if mode == "boundary":
        execute(folder, runner + ".py", "verify")
        if name == "fresh-process":
            execute(folder, "external.py", "verify")
        if name == "tree-join":
            execute(folder, "in_memory.py", "verify")
        return
    if mode == "stress":
        execute(folder, runner + ".py", "verify")
        execute(folder, "tables.py", "--check", "RESULTS.md")
        if name == "ties":
            execute(folder, "qualify.py", "--check")
            execute(folder, "audit.py", "..", "--self-test")
        if name in ("rank-width", "rank-prefix"):
            execute(folder, "stress.py")
        if name == "rank-prefix":
            execute(folder, "edges.py")
        if name == "rank-route":
            execute(folder, "mix.py", "--check", "MIX.md")
        if name == "rank-launch":
            execute(folder, "check.py")
        if name in ("one-shot", "rank-launch"):
            execute(folder, "repeat.py", "verify")
        return
    if mode == "scanner":
        execute(folder, runner + ".py", "verify")
        execute(folder, "tables.py", "dev", "--check", "DEVELOPMENT.md")
        execute(folder, "tables.py", "confirm", "--check", "RESULTS.md")
        return
    execute(folder, runner + ".py", "--verify", *files)
    if mode == "check":
        execute(folder, "tables.py", "--check", "RESULTS.md")
    elif mode == "tables":
        compare(folder, execute(folder, runner + ".py", "--tables", *files))
    elif mode == "stdout":
        script = "report.py" if name == "locality" else "tables.py"
        compare(folder, execute(folder, script, *PAIR))
    elif mode == "file":
        with TemporaryDirectory() as temp:
            target = Path(temp) / "report.md"
            execute(folder, "tables.py", *PAIR, "--out", str(target))
            compare(folder, target.read_bytes())
    else:
        raise ValueError(mode)
    if name == "real-docs":
        execute(folder, "tables.py", "--audit", "--check", "AUDIT.md")
    if name == "first-maps":
        execute(folder, "calls.py", "--check", "CALLS.md")
    if name == "baseline":
        compare(folder, execute(folder, "pooled.py"), "POOLED.md")
    if name == "declared":
        execute(folder, "tables.py", "--coverage", "--check", "COVERAGE.md")
    if name in ("kernels", "first", "portable-map", "dual", "total"):
        execute(folder, "tables.py", "--development", "--check", "DEVELOPMENT.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true",
                        help="also check deferred and declared against local Git history")
    args = parser.parse_args()
    studies = STUDIES | HISTORY if args.history else STUDIES
    for name, spec in studies.items():
        check(name, *spec)
        print("Verified", "portable" if name == "." else name, flush=True)
    folder = ROOT / "transfer"
    compare(folder, execute(folder, "report.py"), "README.md")
    print(f"Verified {len(studies)} paired studies and the specialist transfer index.")
    if not args.history:
        print("Use --history in a complete Git checkout for deferred and declared.")
    print("No fresh timings collected. See the individual guides for execution replay.")


if __name__ == "__main__":
    main()
