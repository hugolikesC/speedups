"""Replayable valid-input differential audit for opaque interval engines."""
import argparse
from collections import Counter
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oracle
import corpus
from corpus import need
from reduce_case import category, shrink

CODES = tuple((chr(64+i//26) if i >= 26 else "") + chr(65+i%26) for i in range(99))
FILES = ("audit.py", "oracle.py", "corpus.py", "reduce_case.py", "PLAN.md")
FORMAT = "interval-counterexample-v1"


def digest(data):
    return sha256(data).hexdigest()


def wire(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode()


def unique(pairs):
    d = dict(pairs)
    need(len(d) == len(pairs), "duplicate JSON key")
    return d


def module(source, name):
    mod = ModuleType(name)
    mod.__file__ = source.co_filename
    sys.modules[name] = mod
    exec(source, mod.__dict__)
    return mod


def load(source, path, base):
    code = compile(source, str(path), "exec")

    def fresh():
        fn = module(code, "_audit_candidate").make
        need(callable(fn), "make must be callable")
        return partial(fn, base)
    return fresh


def equal(x, y):
    if type(x) is not type(y):
        return False
    if type(y) is tuple:
        return len(x) == len(y) and all(equal(a, b) for a, b in zip(x, y))
    return x == y


def safe(x, depth=0):
    """Expose only short built-in numerical outcomes, never arbitrary repr or exception text."""
    if type(x) is oracle.Opaque and depth < 4:
        return safe(x.value, depth+1)
    if x is None or type(x) is bool or (type(x) is int and x.bit_length() <= 256):
        return x
    if type(x) is tuple and len(x) <= 6 and depth < 5:
        return [safe(v, depth+1) for v in x]
    return "invalid shape or type"


def mismatch(got, expected, law):
    if expected is None:
        return None if got is None else "mutator return"
    if type(got) is not tuple or len(got) != 2:
        return "reply shape"
    if not equal(got[0], expected[0]):
        return "outgoing state"
    value = got[1]
    if law != "last" and expected[1] is not None:
        if type(value) is not oracle.Opaque:
            return "opaque result type"
        value = value.value
    if not equal(value, expected[1]):
        return "ordered contribution"
    return None


def evaluate(fresh, case, expected=None):
    corpus.validate(case)
    if expected is None:
        expected = oracle.reference(case)
    values = oracle.atoms()
    items = tuple(values[i] for i in case["items"])
    engines, held = [], []
    op, at, phase = "make", -1, "construction"
    try:
        make = fresh()
        for lane in range(case["lanes"]):
            scan, join, identity = oracle.callbacks(case, lane)
            opts = dict(width=case["width"], states=case["states"])
            if opts == dict(width=128, states=1) and lane == 0:
                opts.clear()
            engines.append(make(items, scan, join, identity, **opts))
        phase = "immediate"
        for at, (lane, op, *args) in enumerate(case["ops"]):
            obj = engines[lane]
            if op == "edit":
                value = obj.replace(tuple((i, values[x]) for i, x in args[0]))
            elif op == "clear":
                value = obj.clear()
            else:
                value = getattr(obj, op)(*args)
            held.append(value)
            reason = mismatch(value, expected[at], case["law"])
            if reason:
                return dict(at=at, op=op, phase=phase, kind=reason,
                            expected=safe(expected[at]), observed=safe(value))
        if held:
            del obj
        del engines
        phase = "retained"
        for at, value in enumerate(held):
            op = case["ops"][at][1]
            reason = mismatch(value, expected[at], case["law"])
            if reason:
                return dict(at=at, op=op, phase=phase, kind=reason,
                            expected=safe(expected[at]), observed=safe(value))
    except oracle.Excess:
        return dict(at=at, op=op, phase=phase, kind="work limit")
    except oracle.Forbidden:
        return dict(at=at, op=op, phase=phase, kind="forbidden access or invalid scan")
    except Exception as error:
        tag = type(error).__name__ if type(error).__module__ == "builtins" else "application"
        return dict(at=at, op=op, phase=phase, kind="exception " + tag)
    return None


def suite(base):
    tests = []
    for i, case in enumerate(corpus.cases()):
        corpus.validate(case)
        expected = oracle.reference(case)
        need(evaluate(lambda: base, case, expected) is None, f"base disagrees with oracle at {i}")
        tests.append((case, expected))
    return tests


def audit(path, base, tests):
    if not path.is_file():
        return dict(status="missing")
    raw = path.read_bytes()
    record = dict(sha256=digest(raw))
    try:
        fresh = load(raw, path, base)
        fresh()
    except Exception:
        return dict(record, status="import error")
    for i, (case, expected) in enumerate(tests):
        problem = evaluate(fresh, case, expected)
        if problem is not None:
            if problem["kind"] == "work limit":
                return dict(record, status="work limit", case_number=i, case=case, issue=problem,
                            one_operation_minimal=False, simplification_replays=0,
                            original_ops=len(case["ops"]), original_items=len(case["items"]))
            minimal = shrink(case, problem, lambda x: evaluate(fresh, x))
            status = ("counterexample" if wire(evaluate(fresh, minimal["case"])) ==
                      wire(minimal["issue"]) else "unstable")
            return dict(record, status=status, case_number=i, **minimal)
    return dict(record, status="passed")


def replay(record, path, base, replacement=False):
    need("case" in record and "issue" in record, "no witness for this entry")
    case = record["case"]
    corpus.validate(case)
    source = path.read_bytes()
    need(replacement or digest(source) == record["sha256"], "candidate hash differs")
    need(evaluate(lambda: base, case) is None, "base disagrees on witness")
    fresh = load(source, path, base)
    found = evaluate(fresh, case)
    if replacement:
        need(found is None, "replacement failed the saved case")
    else:
        need(found is not None and wire(found) == wire(record["issue"]), "different failure")
        if record["one_operation_minimal"]:
            for i in range(len(case["ops"])):
                smaller = dict(case, ops=case["ops"][:i] + case["ops"][i+1:])
                other = evaluate(fresh, smaller)
                need(other is None or category(other) != category(found), "witness is reducible")
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--all", action="store_true")
    action.add_argument("--single", type=Path)
    action.add_argument("--replay", type=Path)
    parser.add_argument("--code")
    parser.add_argument("--source", type=Path, help="explicit trusted source for replay")
    parser.add_argument("--replacement", action="store_true")
    parser.add_argument("--base", type=Path, default=HERE.parent.parent / "interval.py")
    parser.add_argument("--held-directory", type=Path, default=HERE.parent)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if (not __debug__ or bool(args.out) == bool(args.replay) or (args.out and args.out.exists())
            or ((args.code or args.source or args.replacement) and not args.replay)
            or (args.replacement and not args.source)):
        parser.error("use a fresh --out for scans and explicit --source for --replacement")
    blob = args.base.read_bytes()
    base = module(compile(blob, str(args.base), "exec"), "_audit_base").Interval
    pins = {f: digest((HERE/f).read_bytes()) for f in FILES}
    pins["base"] = digest(blob)
    if args.replay:
        data = json.loads(args.replay.read_bytes(), object_pairs_hook=unique)
        saved = data["record"]
        need(set(data) == {"record", "sha256"} and data["sha256"] == digest(wire(saved))
             and saved["format"] == FORMAT and saved["pins"] == pins, "audit identity")
        cases = list(corpus.cases())
        need(saved["corpus"] == digest(wire(cases)) and saved["cases"] == len(cases),
             "corpus changed")
        code = args.code or "single"
        need(code in CODES or (code == "single" and args.source), "use --code or --source")
        path = args.source or args.held_directory / code / "candidate.py"
        finding = replay(saved["entries"][code], path, base, args.replacement)
        print("Replacement passed saved case." if finding is None else "Reproduced", finding or "")
        return
    paths = ({"single": args.single} if args.single else
             {code: args.held_directory / code / "candidate.py" for code in CODES})
    if args.all:
        need(args.held_directory.is_dir(), "missing candidate root")
    tests = suite(base)
    entries = {code: audit(path, base, tests) for code, path in paths.items()}
    record = dict(format=FORMAT, pins=pins, corpus=digest(wire([x for x, _ in tests])),
                  cases=len(tests), entries=entries)
    with args.out.open("xb") as file:
        file.write(wire(dict(record=record, sha256=digest(wire(record)))) + b"\n")
    print("Per-file statuses", dict(Counter(x["status"] for x in entries.values())))
    for code, row in entries.items():
        if "issue" in row:
            print(code, row["status"], row["issue"]["kind"], len(row["case"]["ops"]), "operations")


if __name__ == "__main__":
    main()
