"""Cold-stream contract checks for pure batched lookups."""
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
import sys

from controls import CONTROLS

HERE = Path(__file__).resolve().parent
CANDIDATES = "BCDEFR"


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def load(name):
    label = "batch_" + name.replace("/", "_").replace(".", "_")
    spec = spec_from_file_location(label, HERE / name)
    mod = module_from_spec(spec)
    sys.modules[label] = mod
    spec.loader.exec_module(mod)
    return mod


def methods():
    return {**CONTROLS, **{k: load(k + "/candidate.py").run for k in CANDIDATES}}


def expected(fn, batches):
    require(type(batches) is list and batches and all(
        type(ids) is list and all(type(q) is str for q in ids) for ids in batches), "batch types")
    rows = [[fn(q) for q in ids] for ids in batches]
    require(all(type(v) in (bytes, int, str, type(None)) for row in rows for v in row),
            "answer types")
    return rows


def same(row, answers):
    return (type(row) is list and len(row) == len(answers)
            and all(type(x) is type(y) and x == y for x, y in zip(row, answers)))


def limits(batches, k):
    """Use a separate ordered list as the LRU reference."""
    resident = []
    for ids in batches:
        missing = set(ids).difference(resident)
        calls = []
        for q in ids:
            if q in resident:
                resident.remove(q)
            else:
                calls.append(q)
                if len(resident) == k:
                    resident.pop(0)
            resident.append(q)
        yield missing, calls


def inspect(name, run, fn, batches, k, truth):
    """Check answers, fresh output, consumption and the batch work bounds."""
    calls = []
    progress = 0
    saved = [row.copy() for row in batches]

    def source():
        nonlocal progress
        for row in batches:
            progress += 1
            yield row
        progress += 1

    def counted(q):
        require(type(q) is str, "unexpected key type")
        calls.append(q)
        return fn(q)

    out = iter(run(counted, source(), k))
    results, seen = [], set(map(id, batches))
    total = 0
    for i, (answers, (missing, lru)) in enumerate(zip(truth, limits(saved, k), strict=True), 1):
        row = next(out)
        require(progress == i and same(row, answers), f"frame {i} consumption or answers")
        require(id(row) not in seen, "shared list")
        results.append(row)
        seen.add(id(row))
        require(missing <= set(calls) <= set(saved[i-1]), "unexpected or missing evaluation")
        if name == "direct":
            require(calls == saved[i-1], "direct counts")
        elif name in ("lru", "ordered"):
            require(calls == lru, "LRU mismatch")
        else:
            require(len(missing) <= len(calls) <= len(lru), "outside batch work bounds")
            if name == "scratch":
                require(len(calls) == len(missing), "missed scratch minimum")
        total += len(calls)
        calls.clear()
    done = object()
    require(next(out, done) is done and not calls, "trailing output or work")
    require(batches == saved and all(same(x, y) for x, y in zip(results, truth)),
            "changed input or earlier output")
    return [total, len({q for row in saved for q in row})]


def audit(run, name="method"):
    keys = ["", "A", "b", "c", "d", "e", "\u2603", "f"]
    lookup = dict(zip(keys, [None, 0, -1, "", b"", "A", b"x", 2**94]))
    require(list(run(lookup.__getitem__, iter(()), 1)) == [], "empty stream")
    n = 0
    for k in (1, 2, 4):
        for word in product(keys[:3], repeat=4):
            for split in range(5):
                batches = [list(word[:split]), [], list(word[split:]), list(reversed(word))]
                truth = expected(lookup.__getitem__, batches)
                inspect(name, run, lookup.__getitem__, batches, k, truth)
                n += 1
        batches = [keys*3, keys[::-1], [], keys[:2]*13, keys, keys[2:]]
        truth = expected(lookup.__getitem__, batches)
        inspect(name, run, lookup.__getitem__, batches, k, truth)
        n += 1

        def reused():
            buffer = []
            for ids in batches:
                buffer[:] = ids
                yield buffer

        outputs = iter(run(lookup.__getitem__, reused(), k))
        for correct in truth:
            actual = next(outputs)
            require(same(actual, correct), "reused source or output")
            actual.clear()
        require(next(outputs, None) is None, "unexpected frame")
    return {"ok": True, "cases": n}


if __name__ == "__main__":
    for key, run in CONTROLS.items():
        print(key, audit(run, key))
