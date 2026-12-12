"""Independent checks for a decoded batched-cache measurement record."""


def _require(ok, where, reason):
    if not ok:
        raise ValueError(f"{where} {reason}")


def _integer(x, minimum, where):
    _require(type(x) is int and x >= minimum, where, f"must be an integer >= {minimum}")
    return x


def _label(x, where):
    _require(type(x) is str and x.strip(), where, "must be a nonblank string")
    return x


def _by_method(mapping, index, where):
    _require(type(mapping) is dict and len(mapping) == len(index)
             and all(type(k) is str and k in index for k in mapping),
             where, "must contain exactly the listed methods")
    return mapping


def _work(case, index, path):
    _integer(case.get("frames"), 1, path + ".frames")
    outputs = _integer(case.get("outputs"), 0, path + ".outputs")
    work = _by_method(case.get("work"), index, path + ".work")

    # A cold run must evaluate every requested distinct ID at least once.
    for name, pair in work.items():
        where = f"{path}.work[{name!r}]"
        _require(type(pair) is list and len(pair) == 2, where, "must be [calls, distinct]")
        calls = _integer(pair[0], 0, where + "[0]")
        distinct = _integer(pair[1], 0, where + "[1]")
        _require(distinct <= calls and (distinct > 0) == (outputs > 0),
                 where, "has inconsistent distinct-ID or call counts")

    direct, unique = work["direct"]
    lru = work["lru"][0]
    _require(direct == outputs, path, "direct calls must equal outputs")
    _require(lru <= direct, path, "LRU calls exceed direct calls")
    # Even a one-slot LRU cannot evict the only ID in a cold stream.
    _require(unique != 1 or lru == 1, path, "LRU repeated the only distinct ID")
    for name, (calls, distinct) in work.items():
        where = f"{path}.work[{name!r}]"
        _require(distinct == unique, where, "distinct-ID count differs from direct")
        if name not in ("direct", "lru"):
            _require(calls <= lru, where, "calls exceed LRU")


def _rounds(rows, index, path):
    m = len(index)
    _require(type(rows) is list and len(rows) == 2*m, path,
             f"must contain {2*m} measured rounds, excluding both warmups")

    # Independently count method/position and ordered predecessor/successor pairs.
    positions = [[0]*m for _ in range(m)]
    adjacent = [[0]*m for _ in range(m)]
    for ri, row in enumerate(rows):
        where = f"{path}[{ri}]"
        _require(type(row) is dict, where, "must be an object")
        _require(row.get("timed", True) is True and row.get("warmup", False) is False,
                 where, "must be measured")
        order = row.get("order")
        _require(type(order) is list and len(order) == m, where + ".order",
                 "must have one entry per method")
        times = _by_method(row.get("ns"), index, where + ".ns")
        seen = [False]*m
        prev = None
        for slot, name in enumerate(order):
            _require(type(name) is str and name in index and not seen[index[name]],
                     f"{where}.order[{slot}]", "is unknown or repeated")
            cur = index[name]
            seen[cur] = True
            _integer(times[name], 1, f"{where}.ns[{name!r}]")
            positions[cur][slot] += 1
            if prev is not None:
                adjacent[prev][cur] += 1
            prev = cur

    for name, i in index.items():
        for slot, count in enumerate(positions[i]):
            _require(count == 2, path, f"has {name!r} in position {slot} {count} times, expected 2")
        for other, j in index.items():
            if i != j:
                _require(adjacent[i][j] == 2, path,
                         f"has {name!r} immediately before {other!r} "
                         f"{adjacent[i][j]} times, expected 2")


def verify(record):
    """Return True on success. Raise ValueError on a malformed record.

    Accept ordinary JSON containers. Counts are per case, and balance is
    checked separately for every case. No timing or workload is replayed.
    """
    _require(type(record) is dict, "record", "must be an object")
    names = record.get("methods")
    _require(type(names) is list, "methods", "must be a list")
    index = {}
    for i, name in enumerate(names):
        _label(name, f"methods[{i}]")
        _require(name not in index, f"methods[{i}]", "is a duplicate")
        index[name] = i
    _require("direct" in index and "lru" in index, "methods", "must include direct and lru")

    cases = record.get("cases")
    _require(type(cases) is list and cases, "cases", "must be a nonempty list")
    seen = set()
    for i, case in enumerate(cases):
        path = f"cases[{i}]"
        _require(type(case) is dict, path, "must be an object")
        name = _label(case.get("name"), path + ".name")
        _require(name not in seen, path + ".name", "is a duplicate")
        seen.add(name)
        _work(case, index, path)
        _rounds(case.get("rounds"), index, path + ".rounds")
    return True


def _object(pairs):
    # A normal JSON decoder would silently keep only the last repeated key.
    result = {}
    for key, value in pairs:
        _require(key not in result, f"JSON key {key!r}", "is repeated")
        result[key] = value
    return result


def main():
    import argparse
    import json
    from pathlib import Path

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("record", type=Path)
    args = cli.parse_args()
    try:
        data = json.loads(args.record.read_bytes(), object_pairs_hook=_object)
        verify(data)
    except (OSError, ValueError) as exc:
        cli.error(str(exc))
    cases = data["cases"]
    frames = sum(c["frames"] for c in cases)
    outputs = sum(c["outputs"] for c in cases)
    rounds = sum(len(c["rounds"]) for c in cases)
    print(f"Verified {len(cases)} cases, {frames} frames, {outputs} outputs, "
          f"{rounds} measured rounds and {rounds*len(data['methods'])} timings.")


if __name__ == "__main__":
    main()
