"""Synthetic self-test. The optional public replay loads only released methods."""
import argparse
from importlib.util import module_from_spec, spec_from_file_location
from itertools import chain
import json
from pathlib import Path

from probe import _Stream, _streams, audit


def _require(ok, message):
    if not ok:
        raise AssertionError(message)


def _direct(evaluate, initial, frames):
    state = initial.copy()
    for delta, ids in frames:
        state.update(delta)
        yield [evaluate(q, state.get) for q in ids]


def _twice(evaluate, initial, frames):
    """Prime one result, call in reverse, copy the IDs and repeat each call."""
    def generate():
        state = initial.copy()
        for delta, ids in frames:
            state.update(delta)
            answers = []
            for q in reversed(ids):
                evaluate(("!" + q)[1:], state.get)
                answers.append(evaluate(q, state.get))
            answers.reverse()
            yield answers

    stream = generate()
    first = next(stream, None)
    return iter(()) if first is None else chain((first,), stream)


def _retain(evaluate, initial, frames, omit=None):
    """Reuse any old trace with matching reads. An omitted read is a fault."""
    state = initial.copy()
    histories = {}

    def solve(q):
        paths = histories.setdefault(q, [])
        for reads, answer in paths:
            if all(state.get(key) == value for key, value in reads.items()):
                return answer
        observed = {}

        def read(key):
            value = state.get(key)
            if key != omit:
                observed[key] = value
            return value

        answer = evaluate(q, read)
        paths.append((observed, answer))
        return answer

    for delta, ids in frames:
        state.update(delta)
        yield [solve(q) for q in ids]


def _broken(mode):
    remembered = {}

    def run(evaluate, initial, frames):
        if mode == "prefetch":
            frames = list(frames)
        state, shared = initial.copy(), []
        if mode == "early" and initial:
            yield []
        if mode == "late":
            if remembered:
                try:
                    remembered["previous"]("outside", state.get)
                except AssertionError:
                    pass
            remembered["previous"] = evaluate
        previous = None
        for delta, ids in frames:
            state.update(delta)
            if mode == "foreign":
                evaluate("never requested", state.get)
            if mode == "suppressed":
                try:
                    evaluate("never requested", state.get)
                except AssertionError:
                    pass
            if mode == "stop":
                return
            if mode == "skip":
                yield [None] * len(ids)
                continue
            if mode == "leak" and previous is None and evaluate in remembered:
                yield remembered[evaluate].copy()
                continue

            def read(key):
                if mode == "ignored" and key == "unused":
                    return None
                return state.get(key)

            out = [evaluate(q, read) for q in ids]
            if mode == "leak" and previous is None:
                remembered[evaluate] = out.copy()
            if mode == "coerce":
                out = [0 if value is False else value for value in out]
            if mode == "initial":
                initial.update(delta)
            if mode == "requests":
                ids.reverse()
            if mode == "edits":
                delta.clear()
            if mode == "reuse":
                shared[:] = out
                out = shared
            if mode == "alias" and not ids:
                out = ids
            if mode == "clobber" and previous is not None:
                previous.clear()
            previous = out
            yield out
        if mode == "extra":
            yield []

    return run


def self_test():
    direct = audit(_direct)
    _require(direct["ok"] and direct["calls"] == direct["outputs"], direct)
    _require(direct["reads"] == direct["direct_reads"], direct)
    double = audit(_twice)
    _require(double["calls"] == 2 * direct["calls"], double)
    _require(double["reads"] == 2 * direct["reads"], double)
    retained = audit(_retain)
    _require(retained["calls"] == direct["minimum_calls"], retained)
    _require(retained["reads"] == direct["minimum_reads"], retained)
    json.dumps([direct, double, retained], allow_nan=False)

    def incomplete(evaluate, initial, frames):
        return _retain(evaluate, initial, frames, omit="unused")

    faults = {
        "prefetch": "lookahead",
        "early": "without corresponding input",
        "late": "outside current requests",
        "foreign": "outside current requests",
        "suppressed": "outside current requests",
        "stop": "missing output",
        "skip": "missing evaluation",
        "leak": "missing evaluation",
        "ignored": "incorrect read",
        "coerce": "got 0, expected False",
        "initial": "initial mutation",
        "requests": "input mutation",
        "edits": "input mutation",
        "reuse": "fresh list",
        "alias": "fresh list",
        "clobber": "wrong output length",
        "extra": "extra output",
        "incomplete": "missing evaluation",
    }
    for mode, reason in faults.items():
        try:
            audit(incomplete if mode == "incomplete" else _broken(mode))
        except AssertionError as exc:
            _require(reason in str(exc), (mode, str(exc)))
        else:
            raise AssertionError(f"missed fault {mode}")
    _require(_panels(_direct) == (143, 0, 0), "panel reference")
    print(f"Accepted three legal policies and caught {len(faults)} deliberate faults.")
    print("Direct", json.dumps(direct, sort_keys=True))


def _panels(run):
    """Check raw calls without observer overhead, with and without a singleton."""
    def fetch(q, read):
        return read(q)

    widths = [*range(24, 161), 192, 256, 511, 1024, 2049, 4095]
    failures = [0, 0]
    for n in widths:
        for single in (0, 1):
            names = [f"field{i}" for i in range(n)]
            value = (0, b"", "", 5)[n % 4]
            again = [("!" + q)[1:] for q in names]
            frames = [({}, names), ({names[0]: value}, []), ({}, names[:single]),
                      (dict.fromkeys(names[3:], 1), again)]
            expected = [[None] * n, [], [value] * single, [value, None, None] + [1] * (n - 3)]
            actual = list(run(fetch, {}, iter(frames)))
            if (len(actual) != len(expected)
                    or any(type(row) is not list or len(row) != len(want)
                           or any(type(x) is not type(y) or x != y for x, y in zip(row, want))
                           for row, want in zip(actual, expected))):
                failures[single] += 1
    return len(widths), *failures


def _load(path):
    spec = spec_from_file_location("_released_" + path.parent.name + "_" + path.stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def replay(root):
    methods = dict(_load(root / "controls.py").CONTROLS)
    for label in ("A", "B", "E", "trie"):
        methods[label] = _load(root / label / "candidate.py").run

    failed = False
    for name, run in methods.items():
        try:
            report = audit(run)
        except Exception as exc:
            failed = True
            print(name, "FAIL", str(exc))
            # Also report independent witnesses beyond the first failure.
            for fixture in _streams():
                try:
                    _Stream(*fixture).exercise(run, set())
                except Exception as witness:
                    if str(witness) != str(exc):
                        print(name, "FAIL", str(witness))
        else:
            print(name, "OK", report["calls"], "calls", report["reads"], "reads")
        try:
            n, without, with_one = _panels(run)
        except Exception as exc:
            failed = True
            print(name, "panel replay error", str(exc))
        else:
            print(name, n, "widths. Failures without singleton", without, "with singleton", with_one)
            failed |= bool(without or with_one)
    return failed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", type=Path, metavar="BENCHMARKS/CHANGES")
    args = parser.parse_args()
    self_test()
    if args.public and replay(args.public):
        raise SystemExit(1)
