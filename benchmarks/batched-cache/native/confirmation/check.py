"""Audit the comparison, including the case where hit counts conceal an expensive miss."""
from copy import deepcopy
import sys

import drive as d
from drive import require


def probes():
    # LRU(2) gets the middle a, delayed eviction gets the final a.
    # Changing the question to unequal per-ID costs requires a different trace.
    batches = [list("ab"), list("abca")]
    p, calls = d.expected_calls(batches, 1)
    a, b = d.module("A/check"), d.module("B/bounds")
    require(p == 3 and a.threshold(batches, 1) == (3, 3, 5), "preserve")
    require(b.analyze(batches, 1)["required"] == 2, "calls")
    require(calls["chain"] == [list("ab"), list("ac")], "boundary")
    # Same total misses, but a different distribution over IDs.
    batches = [list("ab"), list("acb")]
    results = b.analyze(batches, 1)
    require(results["calls"] == 4 and results["required"] == 2,
            "count threshold")
    larger = [row for _, row in d.m.check.limits(batches, 2)]
    target = d.expected_calls(batches, 1)[1]["chain"]
    require(target == [list("ab"), list("ac")] and larger == [list("ab"), list("cb")],
            "distinct misses")
    costs = {"a": 1, "b": 1000, "c": 1}
    def charge(trace):
        return sum(costs[x] for row in trace for x in row)
    require(charge(target) == 1003 and charge(larger) == 2002, "different costs")
    print("Equal call counts can hide unequal costs.")


def negative():
    original = d.read("apps-16-315-325741.json")
    d.verify(original)
    errors = [
        (("cases", 0, "rounds", 0, "ns", "chain"), False, True),
        (("cases", 0, "rounds", 0, "order"), [], True),
        (("cases", 1, "rounds", 0, "ns", "lru"), 0, True),
        (("cases", 1, "rounds", 1, "ns", "larger"), 54321, False),
        (("cases", 1, "work", "larger", 0), 0, True),
        (("cases", 0, "peak"), 1234567, True),
        (("cases", 2, "required"), 0, True),
        (("cases", 2, "preserve"), -1, True),
        (("cases", 1, "answer_sha256"), "0" * 64, True),
        (("methods", 1), "invalid", True),
        (("seed",), 117, True),
        (("sources", "drive.py"), "0" * 64, True),
        (("stage",), "apps-4", True),
    ]
    for path, val, rehash in errors:
        record = deepcopy(original)
        target = record
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = val
        if rehash:
            record["sha256"] = d.m.signature(record)
        try:
            d.verify(record)
        except ValueError:
            continue
        raise AssertionError(f"accepted changed data at {path}")
    print(f"Rejected {len(errors)} altered timing records.")


if __name__ == "__main__":
    probes()
    if sys.argv[1:] != ["--examples"]:
        require(len(sys.argv) == 1, "use --examples or no arguments")
        negative()
