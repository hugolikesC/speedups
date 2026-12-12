"""Six batch-local implementations and checks of the shared public interface."""

from hashlib import sha256
from pathlib import Path
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import speedups
from speedups import AdaptiveMap

PUBLIC = Path(speedups.__file__).resolve().parents[1] / "benchmarks" / "universal"
CANDIDATES = {m: PUBLIC / m / "candidate.py" for m in ("E", "F")}


def comprehension(fn, items, key=None):
    return [fn(x) for x in items], len(items)


def direct_map(fn, items, key=None):
    values = list(map(fn, items))
    if len(values) != len(items):
        raise RuntimeError("Callback stopped iteration")
    return values, len(items)


def once(fn, items, key=None):
    memo = {}
    missing = object()
    out = []
    for x in items:
        k = x if key is None else key(x)
        y = memo.get(k, missing)
        if y is missing:
            memo[k] = y = fn(x)
        out.append(y)
    return out, len(memo)


def adaptive(fn, items, key=None):
    op = AdaptiveMap(fn, key=key)
    out = op(items)
    return out, op.last.evaluations


METHODS = dict(comp=comprehension, map=direct_map, once=once, adaptive=adaptive)
METHODS.update({m: runpy.run_path(str(path))["run"] for m, path in CANDIDATES.items()})


def digests():
    return {m: sha256(path.read_bytes()).hexdigest() for m, path in CANDIDATES.items()}


def reference(case):
    items = case.make()
    keys = items if case.key is None else list(map(case.key, items))
    count = len(set(keys))
    return [case.fn(x) for x in items], count


def validate(name, out, calls, expected, distinct):
    if type(out) is not list or out != expected:
        raise AssertionError(f"Invalid result in {name}")
    if type(calls) is not int or not distinct <= calls <= len(expected):
        raise AssertionError(f"Invalid call count in {name}")
    if name in ("comp", "map") and calls != len(expected) or name == "once" and calls != distinct:
        raise AssertionError(f"Incorrect baseline count in {name}")
