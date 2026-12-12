"""Independent structural audit of a cold-cache confirmation record."""
import json


_METHODS = ("direct", "lru", "larger", "unlimited", "chain")
_STAGES = {"apps-16": 16, "apps-64": 64, "familiar-16": 16, "familiar-64": 64}


def _require(ok, field, reason):
    if not ok:
        raise ValueError(f"{field} {reason}")


def _positive(x):
    return type(x) is int and x > 0


def _roster(value, kind, path):
    _require(type(value) is kind and len(value) == len(_METHODS)
             and all(type(k) is str for k in value) and set(value) == set(_METHODS),
             path, "must contain each of the five methods exactly once")


def _counts(case, capacity, path):
    for k in ("frames", "outputs", "peak"):
        _require(_positive(case.get(k)), f"{path}.{k}", "must be a positive integer")
    work = case.get("work")
    _roster(work, dict, path + ".work")
    for k, pair in work.items():
        _require(type(pair) is list and len(pair) == 2 and all(map(_positive, pair)),
                 f"{path}.work[{k!r}]", "must be [calls, distinct IDs] with positive integers")
    distinct = work["direct"][1]
    _require(all(pair[1] == distinct for pair in work.values()), path,
             "has unequal distinct-ID counts")
    direct, lru, larger, unlimited, chain = (work[k][0] for k in _METHODS)
    _require(direct == case["outputs"], path, "direct calls must equal outputs")
    _require(unlimited == distinct, path, "unlimited must call once per distinct ID")
    _require(unlimited <= larger <= chain <= lru <= direct, path, "inconsistent call counts")

    peak = case["peak"]
    _require(peak <= distinct, path, "peak exceeds the distinct-ID count")
    if peak <= capacity:
        _require(peak == distinct == lru, path, "a stream fitting the LRU cannot evict")
    if peak == distinct:
        _require(larger == distinct, path, "the larger cache holds all IDs")

    # On each list the chain calls equal the increase in retained count
    # plus the number trimmed. At most max(peak - capacity, 0) are trimmed.
    bound = min(capacity, distinct) + case["frames"] * max(0, peak - capacity)
    _require(chain <= bound, path, "chain calls exceed the frame and peak bound")


def _rounds(rows, path):
    m = len(_METHODS)
    _require(type(rows) is list and len(rows) == 2*m, path, "must have ten measured rounds")
    positions = {k: [0]*m for k in _METHODS}
    neighbors = {(a, b): 0 for a in _METHODS for b in _METHODS if a != b}
    for i, row in enumerate(rows):
        label = f"{path}[{i}]"
        _require(type(row) is dict, label, "must be an object")
        _require(row.get("timed", True) is True and row.get("warmup", False) is False,
                 label, "must exclude warmups")
        order, times = row.get("order"), row.get("ns")
        _roster(order, list, label + ".order")
        _roster(times, dict, label + ".ns")
        for slot, k in enumerate(order):
            _require(_positive(times[k]), f"{label}.ns[{k!r}]", "must be a positive integer")
            positions[k][slot] += 1
            if slot:
                neighbors[order[slot-1], k] += 1
    _require(all(row == [2]*m for row in positions.values()), path, "unbalanced positions")
    _require(all(count == 2 for count in neighbors.values()), path, "unbalanced neighbors")


def verify(data):
    """Return True or raise ValueError. Validate each case independently."""
    _require(type(data) is dict, "record", "must be an object")
    stage = data.get("stage")
    _require(type(stage) is str and stage in _STAGES, "stage", "is unknown")
    names = data.get("methods")
    _roster(names, list, "methods")
    _require(tuple(names) == _METHODS, "methods", "has the wrong roster order")
    if "build_ns" in data:
        times = data["build_ns"]
        _require(type(times) is dict and times and all(map(_positive, times.values())),
                 "build_ns", "must contain positive integer times")
    cases = data.get("cases")
    _require(type(cases) is list and cases, "cases", "must be a nonempty list")
    seen = set()
    for i, case in enumerate(cases):
        path = f"cases[{i}]"
        _require(type(case) is dict, path, "must be an object")
        name = case.get("name")
        _require(type(name) is str and name.strip() and name not in seen,
                 path + ".name", "must be a unique nonblank string")
        seen.add(name)
        _counts(case, _STAGES[stage], path)
        _rounds(case.get("rounds"), path + ".rounds")
    return True


def _unique(pairs):
    obj = {}
    for key, value in pairs:
        _require(key not in obj, f"JSON key {key!r}", "is repeated")
        obj[key] = value
    return obj


def _nonfinite(value):
    raise ValueError(f"Invalid JSON number {value}")


def loads(raw):
    """Preserve evidence of duplicate keys that an ordinary JSON load loses."""
    return json.loads(raw, object_pairs_hook=_unique, parse_constant=_nonfinite)


if __name__ == "__main__":
    from argparse import ArgumentParser
    from pathlib import Path

    parser = ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    args = parser.parse_args()
    try:
        record = loads(args.record.read_bytes())
        verify(record)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Verified {len(record['cases'])} cases in {record['stage']}.")
