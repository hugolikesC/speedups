"""Validate accelerator records and regenerate their reports without measuring.

Run against a trusted checkout. The default works in a full source archive.
Use --history to include studies that require older local Git objects.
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
    "sum-query": ("audit", (), "boundary"),
    "periodic": ("audit", (), "boundary"),
    "range-sums": ("audit", (), "boundary"),
    "query-command": ("audit", (), "boundary"),
    "workflow-steps": ("audit", (), "boundary"),
    "assignments": ("audit", (), "boundary"),
    "step-command": ("audit", (), "boundary"),
    "range-command": ("audit", (), "boundary"),
    "piecewise": ("audit", (), "boundary"),
    "piecewise/short": ("audit", (), "boundary"),
    "piecewise/overlap": ("audit", (), "boundary"),
    "rounded": ("audit", (), "boundary"),
    "blended": ("audit", (), "boundary"),
    "blended/interface": ("audit", (), "boundary"),
    "lattice-sums/quartic": ("audit", (), "boundary"),
    "lattice-sums/quartic/native": ("audit", (), "boundary"),
    "first-command/boundaries": ("audit", (), "boundary"),
    "first-command/expanded": ("audit", (), "boundary"),
    "first-command/expanded/repeat": ("audit", (), "boundary"),
    "lattice-sums": ("audit", (), "boundary"),
    "lattice-sums/interface": ("audit", (), "boundary"),
    "grid-totals": ("audit", (), "boundary"),
    "grid-totals/interface": ("audit", (), "boundary"),
    "formula-sums": ("audit", (), "boundary"),
    "formula-sums/interface": ("audit", (), "boundary"),
    "formula-sums/native": ("audit", (), "boundary"),
    "formula-sums/native/command": ("audit", (), "boundary"),
    "ordinary-loops": ("audit", (), "boundary"),
    "ordinary-loops/analysis": ("audit", (), "boundary"),
    "ordinary-loops/broader": ("audit", (), "boundary"),
    "ordinary-loops/expressions": ("audit", (), "boundary"),
    "ordinary-loops/routes": ("audit", (), "boundary"),
    "ordinary-loops/field": ("audit", (), "boundary"),
    "ordinary-loops/modules": ("audit", (), "boundary"),
    "ordinary-loops/combinations": ("audit", (), "boundary"),
    "ordinary-loops/small-calls": ("audit", (), "boundary"),
    "ordinary-loops/power-sums": ("audit", (), "boundary"),
    "ordinary-loops/plain-sums": ("audit", (), "boundary"),
    "ordinary-loops/range-lengths": ("audit", (), "boundary"),
    "ordinary-loops/small-spans": ("audit", (), "boundary"),
    "guarded-steps": ("audit", (), "boundary"),
    "guarded-steps/first-process": ("audit", (), "boundary"),
    "guarded-steps/first-process/native": ("audit", (), "boundary"),
    "guarded-steps/first-process/native/hybrid": ("audit", (), "boundary"),
    "guarded-steps/first-process/native/hybrid/binding": ("audit", (), "boundary"),
    "guarded-steps/first-process/native/hybrid/binding/ordinary": ("audit", (), "boundary"),
    "guarded-steps/first-process/native/hybrid/linux": ("audit", (), "boundary"),
    "guarded-steps/first-process/native/hybrid/binding/ordinary/command": ("audit", (), "boundary"),
    "guarded-steps/bytes": ("audit", (), "boundary"),
    "guarded-steps/firststep": ("audit", (), "boundary"),
    "guarded-steps/firststep/skips": ("audit", (), "boundary"),
    "guarded-steps/firststep/segments": ("audit", (), "boundary"),
    "guarded-steps/firststep/motifs": ("audit", (), "boundary"),
    "guarded-steps/firststep/patchwork": ("audit", (), "boundary"),
    "guarded-steps/firststep/loading": ("audit", (), "boundary"),
    "direct-launch": ("audit", (), "boundary"),
    "ordinary-loops/single-count": ("audit", (), "boundary"),
    "rounded/interface": ("audit", (), "boundary"),
    "rounded/interface/readers": ("audit", (), "boundary"),
    "rounded/interface/readers/launch": ("audit", (), "boundary"),
    "rounded/native": ("audit", (), "boundary"),
    "rounded/native/selection": ("audit", (), "boundary"),
    "piecewise/command": ("audit", (), "boundary"),
    "piecewise/command/native": ("audit", (), "boundary"),
    "piecewise/command/kernels": ("audit", (), "boundary"),
    "walk-command": ("audit", (), "boundary"),
    "first-command": ("audit", (), "boundary"),
    "event-load": ("audit", (), "boundary"),
    "conditional-sums": ("audit", (), "boundary"),
    "first-command/fast-curve": ("audit", (), "boundary"),
    "first-command/combined": ("audit", (), "boundary"),
    "first-command/combined/split": ("audit", (), "boundary"),
    "first-command/combined/overlap": ("audit", (), "boundary"),
    "first-command/combined/overlap/full": ("audit", (), "boundary"),
    "first-command/packets": ("audit", (), "boundary"),
    "first-command/readers": ("audit", (), "boundary"),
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
    "first-search": ("audit", (), "boundary"),
    "first-search/command": ("audit", (), "boundary"),
    "first-search/further": ("audit", (), "boundary"),
    "first-search/output": ("audit", (), "boundary"),
    "first-search/choice": ("audit", (), "boundary"),
    "first-search/command/stream": ("audit", (), "boundary"),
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


def rank_route():
    """Run the unmodified 0.23.0 ranking audit against its exact source inventory."""
    from hashlib import sha256
    import json
    from shutil import copyfile, copytree
    source = ROOT.parent.parent / "speedups"
    study = ROOT / "rank-route"
    inventory = json.loads((study / "modules313.json").read_bytes())["sources"]
    assert inventory == json.loads((study / "modules315.json").read_bytes())["sources"]
    assert len(inventory) == 56
    archive = ROOT.parent / "archive" / "accelerator_023.py"
    with TemporaryDirectory(prefix="ranking-023-") as temp:
        home = Path(temp)
        package = home / "speedups"
        package.mkdir()
        for name, want in inventory.items():
            if Path(name).name != name or not name.endswith((".py", ".c")):
                raise ValueError("invalid source entry")
            path = archive if name == "accelerator.py" else source / name
            raw = path.read_bytes()
            if sha256(raw).hexdigest() != want:
                raise ValueError(f"historical ranking source mismatch in {name}")
            (package / name).write_bytes(raw)
        base = home / "benchmarks" / "accelerator"
        folder = base / study.name
        copytree(study, folder)
        for rel in ("ties/controls.py", "frontier/driver.py", "frontier/engine/frontier.c",
                    "frontier/modules313.json", "frontier/modules315.json"):
            (base / rel).parent.mkdir(parents=True, exist_ok=True)
            copyfile(ROOT / rel, base / rel)
        execute(folder, "driver.py", "verify")
        execute(folder, "tables.py", "--check", "RESULTS.md")
        execute(folder, "mix.py", "--check", "MIX.md")


def check(name, runner, files, mode):
    if name == "rank-route":
        return rank_route()
    folder = ROOT / name
    if mode == "boundary":
        execute(folder, runner + ".py", "verify")
        if name == "direct-launch":
            execute(folder, "three.py", "verify")
            execute(folder, "external.py", "verify")
        if name == "guarded-steps/firststep/patchwork":
            for study in ("overlap.py", "capacity_time.py", "policy.py", "fragmented.py"):
                execute(folder, study, "verify")
        if name == "ordinary-loops/single-count":
            execute(folder, "corrected/mix.py", "verify")
        if name == "piecewise/overlap":
            execute(folder, "launch.py", "verify")
        if name == "piecewise/short":
            execute(folder, "pairs.py", "verify")
        if name == "first-command":
            execute(folder, "experts.py", "verify")
        if name == "first-command/packets":
            execute(folder, "variants.py", "verify")
        if name == "fresh-process":
            execute(folder, "external.py", "verify")
        if name == "range-sums":
            execute(folder, "audit_launch.py", "verify")
        if name == "periodic":
            execute(folder, "audit_launch.py", "verify")
        if name == "sum-query":
            execute(folder, "audit_documents.py", "verify")
            execute(folder, "parts_audit.py", "verify")
            execute(folder, "cut_audit.py", "verify")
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
                        help="also verify studies that use local Git history")
    parser.add_argument("--rank-route", action="store_true",
                        help="run just the frozen ranking audit for version 0.23.0")
    args = parser.parse_args()
    if args.rank_route:
        rank_route()
        print("Verified the 0.23.0 ranking study and both reports")
        return
    studies = STUDIES | HISTORY if args.history else STUDIES
    for name, spec in studies.items():
        check(name, *spec)
        print("Verified", "portable" if name == "." else name, flush=True)
    folder = ROOT / "transfer"
    compare(folder, execute(folder, "report.py"), "README.md")
    print(f"Verified {len(studies)} paired studies and the specialist transfer index.")
    if not args.history:
        print("Use --history in a complete Git checkout for " + ", ".join(HISTORY) + ".")
    print("No fresh timings collected. See the individual guides for execution replay.")


if __name__ == "__main__":
    main()
