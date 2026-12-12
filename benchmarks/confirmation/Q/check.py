"""Check the diagnostic itself and optionally replay the public methods."""
import argparse
from collections import namedtuple
from functools import cache
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import json
from pathlib import Path
import platform
import sys

from probe import _trace, audit


def _require(test, message):
    if not test:
        raise AssertionError(message)


def _oracle():
    # Identities 0 and 1 share a key. Identity 3 is an outsider equal to 0.
    objects = [[1], [1], [2], [1]]
    total = legal = 0
    for n in range(5):
        for word in product(range(3), repeat=n):
            rows = [objects[s] for s in word]
            groups = [x[0] for x in rows]
            required = sum(1 << groups.index(g) for g in set(groups))
            possible = {
                tuple(word[i] for i in range(n) if mask & (1 << i))
                for mask in range(1 << n) if mask & required == required
            }
            for length in range(n + 2):
                for trace in product(range(4), repeat=length):
                    calls = [objects[s] for s in trace]
                    valid = _trace(rows, groups, calls) is None
                    _require(valid == (trace in possible), (word, trace))
                    total += 1
                    legal += valid
    return dict(traces=total, legal=legal)


def _direct(fn, items, key=None):
    return [fn(x) for x in items], len(items)


def _partial(fn, items, key=None):
    """Project eagerly and recompute some duplicates. Roll back a failed slot."""
    keys = items if key is None else [key(x) for x in items]
    seen, out, calls = {}, [], 0
    for i, (k, x) in enumerate(zip(keys, items)):
        if k not in seen or i % 3 == 0:
            seen[k] = None
            try:
                seen[k] = fn(x)
            except BaseException:
                del seen[x if key is None else key(x)]
                raise
            calls += 1
        out.append(seen[k])
    return out, calls


def _forward(fn, items, key=None):
    """A local forwarding function isolates cache accounting from fn metadata."""
    if key is not None:
        return _partial(fn, items, key)

    @cache
    def lookup(x):
        return fn(x)

    out = [lookup(x) for x in items]
    return out, lookup.cache_info().misses


def _controls():
    # Each control must trigger its intended diagnostic.
    def copied(fn, items, key=None):
        return _direct(fn, [x[:] if type(x) is list else x for x in items])

    def swapped(fn, items, key=None):
        if len(items) < 2:
            return _direct(fn, items)
        out = [fn(x) for x in items[:-2]]
        last = fn(items[-1])
        out.extend((fn(items[-2]), last))
        return out, len(items)

    def last(fn, items, key=None):
        keys = items if key is None else list(map(key, items))
        reps = dict(zip(keys, items))
        results = {k: fn(x) for k, x in reps.items()}
        return [results[k] for k in keys], len(reps)

    def collisions(fn, items, key=None):
        return _partial(fn, items, lambda x: hash(x if key is None else key(x)))

    def missing(fn, items, key=None):
        out, _ = _direct(fn, items)
        return out, sum(v is not None for v in out)

    def rollback(fn, items, key=None):
        originals = items[:]
        items.reverse()
        try:
            return _direct(fn, originals)
        finally:
            items.reverse()

    def swallowed(fn, items, key=None):
        try:
            return _direct(fn, items)
        except StopIteration:
            return [], 0

    def late(fn, items, key=None):
        try:
            return _direct(fn, items)
        except KeyError:
            if key is not None:
                key(items[-1])
            raise

    def continued(fn, items, key=None):
        try:
            return _direct(fn, items)
        except KeyError:
            fn(items[-1])
            raise

    def changed(fn, items, key=None):
        try:
            return _direct(fn, items)
        except KeyError as exc:
            raise KeyError(*exc.args) from exc

    buffer = []

    def shared(fn, items, key=None):
        buffer[:] = [fn(x) for x in items]
        return buffer, len(items)

    def coerced(fn, items, key=None):
        out, n = _direct(fn, items)
        return [0 if value is False else value for value in out], n

    def released(fn, items, key=None):
        out, n = _direct(fn, items)
        for x in items:
            if type(x) is memoryview:
                x.release()
        return out, n

    def stop_value(fn, items, key=None):
        try:
            return _direct(fn, items)
        except StopIteration as exc:
            exc.value = None
            raise

    depth = 0
    inner_buffer = []

    def nested(fn, items, key=None):
        nonlocal depth
        depth += 1
        try:
            out, n = _direct(fn, items)
            if depth > 1:
                inner_buffer[:] = out
                return inner_buffer, n
            return out, n
        finally:
            depth -= 1

    return (
        (copied, "nonoriginal argument"),
        (swapped, "call order or multiplicity"),
        (last, "wrong first representative"),
        (collisions, "missed first occurrence"),
        (missing, "call count"),
        (rollback, "input mutation"),
        (swallowed, "suppressed callback failure"),
        (late, "late projection of suffix"),
        (continued, "continued after callback failure"),
        (changed, "changed callback failure"),
        (shared, "earlier output mutation"),
        (coerced, "answers"),
        (released, "input mutation"),
        (stop_value, "changed callback failure"),
        (nested, "earlier output mutation"),
    )


def self_test():
    result = _oracle()
    Pair = namedtuple("Pair", "answers calls")

    def paired(fn, items, key=None):
        return Pair(*_direct(fn, items))

    valid = (_direct, _partial, _forward, paired)
    for method in valid:
        report = audit(method)
        _require(report["ok"], report)
        json.dumps(report, allow_nan=False)
    controls = _controls()
    for method, rule in controls:
        report = audit(method)
        _require(not report["ok"] and rule in {f["rule"] for f in report["failures"]},
                 (method.__name__, rule, report))
        json.dumps(report, allow_nan=False)
    return dict(result, accepted=len(valid), rejected=len(controls))


def _load(path):
    spec = spec_from_file_location("_public_" + path.parent.name + "_" + path.stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def public(root):
    """Load only the public methods, their preserved dependency and the S audit."""
    root = root.resolve()
    frozen = root.parent / "holdout2" / "frozen"
    if "speedups" in sys.modules or not (frozen / "speedups" / "__init__.py").is_file():
        raise RuntimeError("use a fresh interpreter with the frozen public snapshot present")
    sys.path.insert(0, str(frozen))
    try:
        baseline = _load(root / "baselines.py")
    finally:
        sys.path.pop(0)
    suite = _load(root / "S" / "check.py")
    suite.audit(_forward)  # Independently exercise the forwarding control.
    methods = dict(baseline.FIXED, adaptive=baseline.adaptive)
    for letter in "ABCDEFGH":
        methods[letter] = _load(root / letter / "candidate.py").run
    results = {}
    for name, run in methods.items():
        try:
            original = dict(suite.audit(run), ok=True)
        except Exception as exc:
            original = dict(ok=False, exception=type(exc).__name__)
        results[name] = {"S": original, "probe": audit(run)}
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", type=Path, metavar="BENCHMARKS/UNIVERSAL")
    parser.add_argument("--json", action="store_true", help="emit the full reports")
    args = parser.parse_args()
    info = {"python": platform.python_version(), "self_test": self_test()}
    if args.public:
        info["public"] = public(args.public)
    if args.json:
        print(json.dumps(info, allow_nan=False, indent=2))
        return
    print("Python", info["python"], info["self_test"])
    for name, checks in info.get("public", {}).items():
        report = checks["probe"]
        print(f"{name:10} S={checks['S']['ok']!s:5} probe={report['ok']!s:5} "
              f"batches={report['batches']} calls={report['calls']}")
        for failure in report["failures"]:
            print(" ", failure)


if __name__ == "__main__":
    main()
