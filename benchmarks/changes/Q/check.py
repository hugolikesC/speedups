"""Exercise the independent audit with synthetic data only."""
from copy import deepcopy
from itertools import combinations
import json
from math import isclose, sqrt

from audit import by_stage, pooled, verify


_OPTIONS = ("A", "B", "E", "trie")


def _check(ok, message):
    if not ok:
        raise AssertionError(message)


def _reject(operation, data, reason=""):
    try:
        operation(data)
    except ValueError as exc:
        _check(reason in str(exc), f"expected {reason!r}, got {exc}")
        return
    raise AssertionError(f"invalid data accepted by {operation.__name__} ({reason})")


def _orders(methods):
    # Cyclic label translations balance every position. Adjacent differences
    # alternate +1, -2, +3, ... and the reverse contributes their negatives.
    m = len(methods)
    base = [0] + [(i + 1) // 2 if i % 2 else m - i // 2 for i in range(1, m)]
    for pattern in (base, base[::-1]):
        for shift in range(m):
            yield [methods[(x + shift) % m] for x in pattern]


def _example(stage="source", seed=399989, extra=_OPTIONS):
    methods = ["direct", "flush", "validate", "indexed", *extra]
    cases = []
    for letter in ("n" if stage == "source" else "fghjop"):
        for suffix in ("small", "large"):
            # The insertion order of a timing map need not match the schedule.
            rounds = [{"order": order, "ns": dict.fromkeys(reversed(methods), 100)}
                      for order in _orders(methods)]
            work = {k: [12 - i, 2 * (12 - i)] for i, k in enumerate(methods)}
            cases.append(dict(name=f"{letter}-{suffix}", frames=3, outputs=12,
                              work=work, rounds=rounds))
    return dict(stage=stage, seed=seed, python="3.15.3", machine="arm64", os="Darwin",
                hash_seed="280173", methods=methods, cases=cases, sources={})


def _set_medians(record, method, centers2):
    """Place the two central samples between low and high outliers."""
    m = len(record["methods"])
    for case, value in zip(record["cases"], centers2):
        column = [1] * (m - 1) + [value // 2, (value + 1) // 2] + [3 * value] * (m - 1)
        for row, t in zip(case["rounds"], column[::2] + column[1::2]):
            row["ns"][method] = t


def _score_tests():
    left, right = _example(), _example(seed=771217)
    _set_medians(left, "direct", (402, 63))
    _set_medians(left, "A", (201, 63))
    _set_medians(right, "direct", (2, 22))
    _set_medians(right, "A", (64, 22))
    _check(isclose(verify(left)["A"]["geomean"], sqrt(2), rel_tol=1e-15), "one seed")
    # Case ratios 2, 1, 1/32 and 1 have geometric mean 1/2 even though A
    # takes less total time. Pooling the raw timing rounds would lose this.
    scores = pooled([left, right])
    _check(scores["direct"]["total_ns"] == 244.5, "lost half a nanosecond")
    _check(scores["A"] == dict(geomean=0.5, wins=1, wins_gt10=1, worst=1/32,
                               total_ns=175, observations=4, wins_gt10x=0,
                               total_ns_x2=350), scores["A"])
    _check(pooled(iter((right, left))) == scores, "seed order")
    json.dumps(scores, allow_nan=False)

    # Both ratios round to the same float as 1.10. Only the second exceeds it.
    b = 2 ** 53
    _set_medians(left, "direct", (22 * b - 1, 22 * b + 1))
    _set_medians(left, "A", (20 * b, 20 * b))
    _check(verify(left)["A"]["wins_gt10"] == 1, "rounded threshold")
    _set_medians(left, "direct", (2 * b + 1, 22 * b))
    _set_medians(left, "A", (2 * b, 20 * b))
    boundary = verify(left)
    _check(boundary["A"]["wins"] == 2 and boundary["A"]["wins_gt10"] == 0, "strict wins")
    _check(boundary["direct"]["total_ns_x2"] == 24 * b + 1, "large half-unit")
    # Halfway between adjacent floats, rounding can go either direction.
    # Equal ratios must give exactly the same mean and minimum.
    for delta in (5, 15):
        _set_medians(left, "direct", (2 * (b + delta),) * 2)
        _set_medians(left, "A", (2 * b,) * 2)
        scores = verify(left)["A"]
        _check(scores["geomean"] == scores["worst"] == (b + delta) / b, "midpoint")
    _set_medians(left, "direct", (2000, 2002))
    _set_medians(left, "A", (200, 200))
    _check(verify(left)["A"]["wins_gt10x"] == 1, "strict tenfold threshold")

    # The product of the first two ratios would overflow binary64.
    high = 2 ** 701
    _set_medians(left, "direct", (high, high))
    _set_medians(left, "A", (2, 2))
    _set_medians(right, "direct", (2, 2))
    _set_medians(right, "A", (high, high))
    _check(pooled([left, right])["A"]["geomean"] == 1, "reciprocal cancellation")

    m = len(left["methods"])
    for case in left["cases"]:
        for i, row in enumerate(case["rounds"]):
            row["ns"]["direct"], row["ns"]["A"] = (10, 9) if i < m else (30, 1)
    _check(verify(left)["A"]["geomean"] == 4, "ratio of separate medians")

    streams = [_example("streams", seed) for seed in (399989, 771217)]
    for record, factor in zip(streams, (2, 3)):
        _set_medians(record, "A", [2] * 12)
        _set_medians(record, "direct", [2 * factor ** 12] + [2] * 11)
        _check(verify(record)["A"]["geomean"] == factor, "twelfth root")
    combined = pooled(streams)["A"]
    _check(combined["geomean"] == sqrt(6) and combined["wins"] == 2,
           "twenty-fourth root")


def _balance_tests():
    # Each negative preserves the other two properties. Check this directly
    # from the rows before asking the audit to identify the broken invariant.
    for edits, rule in (
        ({0: "01304", 9: "21423"}, "permutation"),
        ({0: "01234", 1: "14203"}, "positions"),
        ({0: "31420", 5: "02413"}, "directed neighbors"),
    ):
        record = _example(extra=("A",))
        methods = record["methods"]
        rounds = record["cases"][0]["rounds"]
        for i, codes in edits.items():
            rounds[i]["order"] = [methods[int(c)] for c in codes]
        rows = [r["order"] for r in rounds]
        edges = [pair for row in rows for pair in zip(row, row[1:])]
        good = {
            "permutation": all(sorted(row) == sorted(methods) for row in rows),
            "positions": all(col.count(k) == 2 for col in zip(*rows) for k in methods),
            "directed neighbors": all(edges.count((a, b)) == 2
                                      for a in methods for b in methods if a != b),
        }
        _check([name for name, ok in good.items() if not ok] == [rule], good)
        _reject(verify, record, rule)


def _valid_tests():
    checked = 0
    for size in range(1, 5):
        for extra in combinations(_OPTIONS, size):
            records = [_example(stage, seed, extra) for seed in (399989, 771217)
                       for stage in ("streams", "source")]
            before = deepcopy(records)
            result = by_stage(records)
            for stage, n in (("streams", 24), ("source", 4)):
                _check(list(result[stage]) == records[0]["methods"], "method order")
                for stats in result[stage].values():
                    _check(stats["observations"] == n and stats["total_ns"] == n * 100, stats)
                    _check(stats["geomean"] == stats["worst"] == 1, stats)
                    _check(stats["wins"] == stats["wins_gt10"] == 0, stats)
            _check(records == before, "audit modified a record")
            checked += 1
    record = _example()
    idle, constant = record["cases"]
    idle["outputs"] = 0
    for value in idle["work"].values():
        value[:] = [0, 0]
    for value in constant["work"].values():
        value[1] = 0
    constant["work"]["A"][0] = 13  # Only fixed controls have an explicit upper bound.
    pooled([json.loads(json.dumps(record)), _example(seed=771217)])
    single = _example()
    single["cases"][0]["work"]["trie"][:] = [1, 2]
    verify(single)
    return checked


def _broken_tests():
    base = _example()
    case, work, row = ("cases", 0), ("cases", 0, "work"), ("cases", 0, "rounds", 0)
    mutations = [
        (("stage",), "other"), (("python",), ""), (("machine",), None), (("os",), []),
        (("python",), "3.9.19"), (("python",), "malformed"),
        (("seed",), 399989.0), (("seed",), 42), (("hash_seed",), 280173),
        (("sources",), []), (("unexpected",), 1), (("cases",), base["cases"][:1]),
        (("methods",), base["methods"][:4]), (("methods", 0), "indexed"),
        (("methods", 4), "B"), (("methods", 7), "unknown"),
        (case + ("name",), "n-large"), (case + ("name",), "f-data"),
        (case + ("frames",), 0), (case + ("frames",), True),
        (case + ("outputs",), -1), (case + ("outputs",), 12.0),
        (case + ("rounds",), base["cases"][0]["rounds"] * 2),
        (work, {}), (work + ("A",), [1]), (work + ("A",), [0, 1]),
        (work + ("trie",), [0, 0]), (work + ("trie",), [1, 3]),
        (work + ("direct",), [12, 0]), (work + ("B",), [6, -1]), (work + ("E",), [True, 0]),
        (work + ("direct",), [11, 22]), (work + ("trie",), [7, 14]),
        (row + ("order",), base["methods"][:-1]), (row + ("ns",), {}),
        (row + ("ns", "A"), True), (row + ("ns", "A"), 0),
        (row + ("ns", "A"), 2.0), (row + ("ns", "extra"), 2),
    ]
    for name in ("flush", "validate", "indexed"):
        mutations.append((work + (name,), [13, 26]))
    for path, bad in mutations:
        record = deepcopy(base)
        node = record
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = bad
        _reject(verify, record)
    empty = _example()
    idle = empty["cases"][0]
    idle["outputs"] = 0
    for counts in idle["work"].values():
        counts[:] = [0, 0]
    idle["work"]["A"][0] = 1
    _reject(verify, empty, "without requests")
    unordered = _example()
    unordered["methods"][4:6] = ["B", "A"]
    _reject(verify, unordered, "method list")
    right = _example(seed=771217)
    _reject(pooled, [base])
    _reject(pooled, [base, base])
    _reject(pooled, [base, _example("streams", 771217)])
    _reject(pooled, [base, _example(seed=771217, extra=("A",))])
    _reject(by_stage, [base, right, _example("streams", extra=("A",)),
                       _example("streams", 771217, ("A",))])
    right["cases"].reverse()
    _reject(pooled, [base, right], "case names")
    right["cases"].reverse()
    right["os"] = "Different OS"
    _reject(pooled, [base, right], "environment")
    return len(mutations) + 9


def main():
    valid = _valid_tests()
    _score_tests()
    _balance_tests()
    broken = _broken_tests()
    print(f"Passed {valid} method lists, exact scoring checks, three isolated schedule "
          f"failures and {broken} other invalid inputs.")


if __name__ == "__main__":
    main()
