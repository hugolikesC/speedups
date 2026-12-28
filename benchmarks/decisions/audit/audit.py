"""Untimed, independent online comparison-policy checks. Only load trusted Python sources."""

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import exercise as e

SLOTS = tuple("ABCDEFGHIJKLMNOPQRSTUVWXYZ") + ("AA",)
POLICIES = HERE.parent / "policies"
SOURCES = ("audit.py", "exercise.py", "probes.py")
RUNTIME = sys.implementation.name + "-" + ".".join(map(str, sys.version_info[:3]))


def need(condition, message):
    if not condition:
        raise ValueError(message)


def inventory(candidate, reference):
    paths = ({"Candidate": candidate} if candidate is not None else
             {name: POLICIES / name / "policy.py" for name in SLOTS})
    files = {k: path.read_bytes() if path.is_file() else None for k, path in paths.items()}
    pins = {k: None if src is None else sha256(src).hexdigest() for k, src in files.items()}
    driver = {k: sha256((HERE / k).read_bytes()).hexdigest() for k in SOURCES}
    meta = dict(format="decision-audit-1", sources=driver, policies=pins, reference=reference)
    return meta, paths, files


def evaluate(label, path, source, groups):
    if source is None:
        return {"load": "missing"}
    key = "_comparison_audit_" + label
    spec = spec_from_file_location(key, path)
    if spec is None:
        return {"load": "expected-python-source"}
    module = module_from_spec(spec)
    sys.modules[key] = module
    try:
        try:
            exec(compile(source, str(path), "exec", dont_inherit=True), module.__dict__)
            if not callable(getattr(module, "make", None)):
                return {"load": "missing-factory"}
        except (Exception, SystemExit) as exc:
            return {"load": type(exc).__name__}
        return e.audit(module.make, groups)
    finally:
        del sys.modules[key]


def verify(body, meta, groups):
    need(type(body) is dict and body.keys() == {"inventory", "runtime", "rows"}
         and e.wire(body["inventory"]) == e.wire(meta) and type(body["runtime"]) is str,
         "sources, roster or reference changed")
    rows = body["rows"]
    need(type(rows) is dict and rows.keys() == meta["policies"].keys(), "wrong slots")
    for slot, row in rows.items():
        need(type(row) is dict, "invalid slot")
        absent = meta["policies"][slot] is None
        if "load" in row:
            need(row.keys() == {"load"} and type(row["load"]) is str
                 and absent == (row["load"] == "missing"), "source status")
            continue
        need(not absent and row.keys() == {"costs", "issues"}, "missing slot state")
        costs, issues = row["costs"], row["issues"]
        need(type(costs) is type(issues) is dict and costs.keys() | issues.keys() == groups.keys()
             and not costs.keys() & issues.keys(), "partial group record")
        for name, s in costs.items():
            watch = name.endswith("capacity")
            extras = {"end_live", "released_live", "solver_live"} if watch else set()
            need(type(s) is dict and s.keys() == set(e.FIELDS) | extras
                 and all(type(s[k]) is int and s[k] >= 0 for k in s if k != "solver_live")
                 and max(s["setup"], s["traced"]) <= s["calls"]
                 and s["traced_checks"] <= 192 * s["traced"]
                 and 0 <= s["checks"] - s["traced_checks"] <= 192 * (s["calls"] - s["traced"]),
                 "work counts")
            if watch:
                need(type(s["solver_live"]) is bool and s["end_live"] <= 128
                     and max(s["end_live"], s["released_live"]) <= s["calls"], "lifetime counts")
        for name, issue in issues.items():
            step = issue["complete_batches"]
            batches = groups[name]
            failure = issue["reason"] in ("exception", "mismatch")
            violation = issue["reason"] in ("answer-limit", "invalid-solver-setting", "factory-result")
            need(type(step) is int and 0 <= step < len(batches) and issue["skipped"] == len(batches)-step-1
                 and ((failure and issue["kind"] == "failure") or (violation and issue["kind"] == "contract"))
                 and issue["phase"] in ("construction", "call", "saved"), "failure metadata")
            if issue["reason"] == "answer-limit":
                need(name.endswith("capacity") and type(issue["retained"]) is int
                     and issue["retained"] > 128, "retention diagnostic")
            cases = {c.label: c for c in batches[step]}
            need(issue["case"] in cases, "failure label")
            if issue["phase"] != "construction":
                i = issue["index"]
                case = cases[issue["case"]]
                need(type(i) is int and 0 <= i < len(case.xs)
                     and type(issue["x"]) is int and case.xs[i] == issue["x"],
                     "failure position")
                if issue["reason"] == "mismatch":
                    need(e.wire(issue["expected"]) == e.wire(e.show(case.answers[i])), "expected reply")
    return rows


def read(path):
    raw = path.read_bytes()
    data = json.loads(raw)
    need(type(data) is dict and data.keys() == {"record", "sha256"} and
         data["sha256"] == e.digest(data["record"]) and raw == e.wire(data) + b"\n",
         "record is not canonical or its digest changed")
    return data["record"]


def report(rows, meta, detail):
    bad = False
    for name in meta["policies"]:
        row = rows[name]
        if "load" in row:
            print(name, "unavailable", row["load"])
            bad = True
            continue
        errors = row["issues"]
        bad |= bool(errors)
        notes = {}
        for group, stats in row["costs"].items():
            flags = e.cautions(stats, meta["reference"][group])
            if flags:
                notes[group] = flags
        print(name, f"{len(row['costs'])} complete groups,", f"{len(errors)} issues,",
              f"{len(notes)} advisory groups")
        for group in meta["reference"]:
            if group in errors:
                print(" ", group, e.wire(errors[group]).decode("ascii"))
            elif detail:
                stats = row["costs"][group]
                ref = meta["reference"][group]
                extra = []
                if "end_live" in stats:
                    extra = [f"live={stats['end_live']} released_live={stats['released_live']}",
                             f"solver_live={stats['solver_live']}"]
                print(" ", group, f"calls={stats['calls']}/{ref['queries']}",
                      f"traced={stats['traced']} setup={stats['setup']}",
                      f"checks={stats['checks']}/{ref['checks']}",
                      f"traced_checks={stats['traced_checks']}", *extra, *notes.get(group, []))
            elif "live-after-release" in notes.get(group, []):
                print(" ", group, "advisory live-after-release")
    return int(bad)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    target = cli.add_mutually_exclusive_group(required=True)
    target.add_argument("--all", action="store_true")
    target.add_argument("--candidate", type=Path, metavar="POLICY.py")
    action = cli.add_mutually_exclusive_group()
    action.add_argument("--out", type=Path, metavar="NEW.json")
    action.add_argument("--verify", type=Path, metavar="FILE")
    action.add_argument("--replay", type=Path, metavar="FILE")
    cli.add_argument("--details", action="store_true")
    args = cli.parse_args(argv)
    if args.out is not None:
        need(not args.out.exists(), "choose a new output path")
    groups, reference = e.prepare()
    meta, paths, files = inventory(args.candidate, reference)
    if args.verify or args.replay:
        previous = read(args.verify or args.replay)
        rows = verify(previous, meta, groups)
        print("Verified", previous["runtime"], e.digest(previous))
    if not args.verify:
        actual = {k: evaluate(k, paths[k], data, groups) for k, data in files.items()}
        body = dict(inventory=meta, rows=actual, runtime=RUNTIME)
        verify(body, meta, groups)
        if args.replay:
            changed = [k for k in actual if e.wire(rows[k]) != e.wire(actual[k])]
            need(not changed, "replay differs in " + ", ".join(changed))
            print("Replayed", RUNTIME)
        if args.out:
            record = e.wire(dict(record=body, sha256=e.digest(body))) + b"\n"
            with args.out.open("xb") as out:
                out.write(record)
            print("Recorded", RUNTIME, e.digest(body))
        rows = actual
    status = report(rows, meta, args.details)
    return 0 if args.verify or args.replay else status


if __name__ == "__main__":
    sys.exit(main())
