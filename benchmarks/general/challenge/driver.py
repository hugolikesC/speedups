"""Compare each frozen proposal with three references on fresh inputs."""

from __future__ import annotations

import argparse
import gc
import importlib.util
from pathlib import Path
from random import Random
import re
import sys
import time

HERE = Path(__file__).resolve().parent
GENERAL = HERE.parent
FRESH = (582461, 917533)
METHODS = ("direct", "strong", "rival", "optimized")
ROUNDS = 8
FORMAT = "general-challenge-1"


def bind(path=GENERAL):
    """Use the screen's exact value contract and platform helpers."""
    global screen, e, t
    spec = importlib.util.spec_from_file_location("_general_screen", path / "trial.py")
    screen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(screen)
    e, t = screen.e, screen.t
    t.need(set(FRESH).isdisjoint((*screen.SEEDS, *screen.VISIBLE)), "overlapping seeds")
    t.need(len(screen.LETTERS) == 99, "study size")


def directories(code):
    t.need(code in screen.LETTERS, "target code")
    return GENERAL / "programs" / code, HERE / code


def _pin(path):
    return t.digest(path.read_bytes()) if path.is_file() else None


def manifest():
    slots = {}
    for code in screen.LETTERS:
        original, rival = directories(code)
        slots[code] = {"program": _pin(original / "trial.py"),
                       "rival": _pin(rival / "competitor.py")}
    return e.seal(dict(format=FORMAT, seeds=list(FRESH), slots=slots,
                       challenge=e.pins(HERE, ["PLAN.md", "driver.py", "summary.py"]),
                       screen=screen.sources()))


def locked():
    data = t.read(HERE / "freeze.json")
    t.need(t.wire(data) == t.wire(manifest()), "changed challenge freeze or sources")
    return data


def available(freeze, code):
    return all(freeze["record"]["slots"][code].values())


def schedule(key):
    """Each four-row block balances positions and immediate predecessors."""
    rng = Random(int(t.digest((FORMAT + "/" + key).encode("ascii"))[:16], 16))
    names = list(METHODS)
    rows = []
    for _ in range(2):
        rng.shuffle(names)
        block = [[names[(i + j) % 4] for j in (0, 1, 3, 2)] for i in range(4)]
        rng.shuffle(block)
        rows.extend(block)
    return rows


class Issue(Exception):
    """Publish bounded diagnostics without payloads, tracebacks or local paths."""

    def __init__(self, where, who, turn, reason, expected=None, actual=None):
        self.details = dict(where=where, method=who, turn=turn, reason=reason)
        if expected is not None:
            self.details.update(expected=t.digest(expected), actual=t.digest(actual))
        super().__init__(self.details)


def failure(where, who, turn, ex):
    reason = type(ex).__name__
    if not re.fullmatch(r"[A-Za-z_]\w{0,79}", reason, re.ASCII):
        reason = "Exception"
    return Issue(where, who, turn, reason)


def attempt(where, who, turn, fn, *args):
    try:
        return fn(*args)
    except Exception as ex:
        raise failure(where, who, turn, ex) from ex


def same(where, who, turn, value, expected):
    actual = attempt(where, who, turn, screen.stamp, value)
    if actual != expected:
        raise Issue(where, who, turn, "mismatch", expected, actual)


def one_case(key, payload, raw, functions, full, tick=None):
    """Use one warm pass. A measured job always includes all eight orders."""
    evidence = dict(input=t.digest(raw), input_literal_bytes=len(raw))
    expected = None
    saved = []
    times = []
    rows = schedule(key) if full else []
    try:
        for turn, order in enumerate((METHODS, *rows)):
            readings = {}
            for name in order:
                fn = functions[name]
                arg = screen.fresh(payload, {})
                if tick is not None:
                    gc.collect(0)
                if turn and tick is not None:
                    begin = tick()
                try:
                    value = fn(arg)
                except Exception as ex:
                    raise failure("call", name, turn, ex) from ex
                if turn and tick is not None:
                    elapsed = tick() - begin
                    t.need(elapsed > 0, "insufficient clock resolution")
                    readings[name] = elapsed
                same("input", name, turn, arg, raw)
                if expected is None:
                    expected = attempt("reply", name, turn, screen.stamp, value)
                else:
                    same("reply", name, turn, value, expected)
                saved.append((turn, name, value))
                del arg, value
            if turn and tick is not None:
                times.append(readings)
        for turn, name, value in saved:
            same("saved", name, turn, value, expected)
        same("source", "program", 0, payload, raw)
    except Issue as problem:
        evidence["failure"] = problem.details
        return evidence
    evidence.update(output=t.digest(expected), output_literal_bytes=len(expected))
    if tick is not None:
        t.need(full and len(times) == ROUNDS, "incomplete timing")
        evidence.update(order=rows, ns=times)
    return evidence


def keys(code, seeds=FRESH):
    return [f"{code}/{kind}/{seed}" for seed in seeds for kind in screen.KINDS]


def run(code, seeds, *, full=False, tick=None):
    """Keep failed cases visible. A failed case contributes no partial times."""
    original, rival = directories(code)
    try:
        mod = attempt("import", "program", 0, t.module, original, "trial.py")
        challenger = attempt("import", "rival", 0, t.module, rival, "competitor.py")
        labels = attempt("labels", "program", 0, screen.headings, mod)
        functions = {}
        for method in METHODS:
            owner, name = (challenger, "competitor") if method == "rival" else (mod, method)
            fn = attempt("api", method, 0, getattr, owner, name)
            if not callable(fn):
                raise Issue("api", method, 0, "notCallable")
            functions[method] = fn
        cases = {}
        for seed in seeds:
            payloads = attempt("cases", "program", 0, mod.cases, seed)
            if type(payloads) is not dict or tuple(payloads) != screen.KINDS:
                raise Issue("cases", "program", 0, "badLabels")
            for kind, arg in payloads.items():
                key = f"{code}/{kind}/{seed}"
                raw = attempt("payload", "program", 0, screen.stamp, arg)
                cases[key] = one_case(key, arg, raw, functions, full, tick)
        if attempt("labels", "program", 0, screen.headings, mod) != labels:
            raise Issue("labels", "program", 0, "changedLabels")
        for kind in screen.KINDS:
            if len({cases[f"{code}/{kind}/{s}"]["input"] for s in seeds}) != len(seeds):
                raise Issue("cases", "program", 0, "duplicateInputs")
        return dict(labels=labels, cases=cases)
    except Issue as problem:
        return dict(failure=problem.details)


def issues(result):
    if "failure" in result:
        return {"setup": result["failure"]}
    return {key: row["failure"] for key, row in result["cases"].items() if "failure" in row}


def record(code, freeze, runtime, tick):
    t.need(available(freeze, code), "missing submission")
    result = run(code, FRESH, full=True, tick=tick)
    return e.seal(dict(format=FORMAT, code=code, freeze=freeze["sha256"],
                       runtime=runtime, result=result))


def _digest(value):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def _diagnostic(problem, setup):
    fields = {"where", "method", "turn", "reason"}
    allowed = ("import", "labels", "api", "cases", "payload") if setup else (
        "call", "input", "reply", "saved", "source")
    t.need(type(problem) is dict and fields <= problem.keys() and
           problem["where"] in allowed and problem["method"] in (*METHODS, "program") and
           type(problem["turn"]) is int and 0 <= problem["turn"] <= (0 if setup else ROUNDS) and
           type(problem["reason"]) is str and re.fullmatch(r"[A-Za-z_]\w{0,79}", problem["reason"],
                                                          re.ASCII), "bad failure details")
    if problem["reason"] == "mismatch":
        fields.update(("expected", "actual"))
        t.need(not setup and all(_digest(problem[k]) for k in ("expected", "actual")) and
               problem["expected"] != problem["actual"], "mismatch evidence")
    t.need(set(problem) == fields, "unknown failure details")


def _evidence(row, name):
    size = row[name + "_literal_bytes"]
    t.need(_digest(row[name]) and type(size) is int and 0 < size <= 1048576,
           f"bad {name} evidence")


def without_clocks(result):
    if "failure" in result:
        return result
    cases = {key: {k: v for k, v in row.items() if k not in ("order", "ns")}
             for key, row in result["cases"].items()}
    return dict(labels=result["labels"], cases=cases)


def verify(data, freeze, *, replay=False):
    item = e.unseal(data)
    code = item["code"]
    t.need(set(item) == {"format", "code", "runtime", "freeze", "result"} and
           item["format"] == FORMAT and item["freeze"] == freeze["sha256"] and
           code in screen.LETTERS and available(freeze, code), "record header")
    e.check_platform(item["runtime"])
    result = item["result"]
    if "failure" in result:
        t.need(set(result) == {"failure"}, "setup failure")
        _diagnostic(result["failure"], True)
    else:
        t.need(set(result) == {"labels", "cases"} and type(result["cases"]) is dict and
               set(result["cases"]) == set(keys(code)), "incomplete case set")
        labels = result["labels"]
        t.need(type(labels) is list and len(labels) == 4 and
               all(type(s) is str and s.isascii() and s.isprintable() and 1 <= len(s) <= 80
                   for s in labels) and len(set(labels)) == 4, "application labels")
        for key, row in result["cases"].items():
            _evidence(row, "input")
            fields = {"input", "input_literal_bytes"}
            if "failure" in row:
                t.need(set(row) == fields | {"failure"}, "partial timings on failure")
                _diagnostic(row["failure"], False)
                continue
            _evidence(row, "output")
            t.need(set(row) == fields | {"output", "output_literal_bytes", "order", "ns"} and
                   row["order"] == schedule(key) and type(row["ns"]) is list and
                   len(row["ns"]) == ROUNDS and all(
                       type(r) is dict and set(r) == set(METHODS) and
                       all(type(n) is int and 0 < n < 2**63 for n in r.values())
                       for r in row["ns"]), key + " timing")
        for kind in screen.KINDS:
            t.need(len({result["cases"][f"{code}/{kind}/{s}"]["input"] for s in FRESH}) ==
                   len(FRESH), "identical input digests")
    if replay:
        actual = run(code, FRESH, full=bool(issues(result)))
        t.need(t.wire(actual) == t.wire(without_clocks(result)), "replay differs " + code)
    return item


def _show(code, result):
    bad = issues(result)
    if bad:
        for key, problem in bad.items():
            print(code, "FAILED", key, problem)
    else:
        print(code, "all eight jobs agree")
    return bool(bad)


def files(paths):
    """Explicit directories contain only recording JSONs, recursively."""
    for path in paths:
        if path.is_dir():
            found = sorted(p for p in path.rglob("*.json") if p.resolve() != (HERE / "freeze.json"))
            t.need(found, "empty recording directory")
            yield from found
        else:
            yield path


def main():
    bind()
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", action="store_true")
    for flag in ("check", "measure"):
        mode.add_argument("--" + flag, choices=screen.LETTERS, metavar="TARGET")
    for flag in ("verify", "replay"):
        mode.add_argument("--" + flag, nargs="+", type=Path, metavar="FILE")
    mode.add_argument("--report", nargs="*", type=Path, metavar="FILE_OR_DIR")
    p.add_argument("--out", type=Path, metavar="NEW")
    args = p.parse_args()
    if not __debug__ or bool(args.measure) != bool(args.out):
        p.error("enable assertions and pair --measure TARGET with --out NEW")
    if args.freeze:
        data = manifest()
        t.save(HERE / "freeze.json", data)
        paired = sum(available(data, code) for code in screen.LETTERS)
        print(paired, "of 99 paired", data["sha256"])
        return
    if args.check:
        result = run(args.check, screen.VISIBLE)
        if _show(args.check, result):
            raise SystemExit(1)
        print(t.fingerprint(result))
        return
    freeze = locked()
    if args.measure:
        if args.out.exists():
            p.error("output already exists")
        data = record(args.measure, freeze, e.platform_info(), time.perf_counter_ns)
        item = verify(data, locked())
        t.save(args.out, data)
        _show(item["code"], item["result"])
        print(data["sha256"])
    elif args.report is not None:
        sys.path.insert(0, str(HERE))
        import summary
        paths = list(files(args.report)) if args.report else sorted(
            f for tag in ("py313.json", "py315.json") for f in HERE.glob("*/" + tag))
        items = [verify(t.read(path), freeze) for path in paths]
        print(summary.render(sys.modules[__name__], freeze, items), end="")
    else:
        for path in files(args.replay or args.verify):
            item = verify(t.read(path), freeze, replay=bool(args.replay))
            print("Checked", path.name)
            _show(item["code"], item["result"])


if __name__ == "__main__":
    main()
