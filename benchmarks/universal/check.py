"""Exercise timing, controls, work audits and independent statistics on tiny inputs."""
from __future__ import annotations

import json
from math import isclose
from random import Random

from compare import FIXED, HERE, adaptive, counter_test, load, measure, require, summarize, verify_order


def main():
    methods = {**FIXED, "adaptive": adaptive}
    seed = 27
    rng = Random(seed)
    cases = []
    for n in (1, 15, 65, 640):
        cases.append((f"number{n}", abs, lambda n=n: [i % 9 - 3 for i in range(n)], None))
        cases.append((f"object{n}", lambda x: x[0] if x[0] else None,
                      lambda n=n: [[i % 3, i] for i in range(n)], lambda x: x[0]))
    data = [measure(case, methods, rng) for case in cases]
    verify_order(data, methods, seed)
    chart = summarize(data, ["adaptive"])
    for case in data:
        for method in methods:
            places = sorted(row["order"].index(method) for row in case["rounds"])
            require(places == list(range(len(methods))), "unbalanced order")
    rows = {c["case"]: {m: [r["results"][m][0] for r in c["rounds"]]
                         for m in methods} for c in data}
    stats = load(HERE / "R/stats.py").summarize(rows, list(FIXED), ["adaptive"])
    observed = stats["candidates"]["adaptive"]["best_per_case"]
    expected = chart["policies"]["adaptive"]
    require(isclose(observed["geomean_ratio"], expected["vs_best_geomean"]), "geomean")
    require(observed["wins"] == expected["wins_best"], "wins")
    require(observed["worst_ratio"] == expected["vs_best_worst"], "worst case")
    json.dumps(stats, allow_nan=False)
    def temporarily_reverse(fn, items, key):
        items.reverse()
        out = [fn(x) for x in items]
        items.reverse()
        return out[::-1], len(items)

    bad = [
        temporarily_reverse,
        lambda fn, items, key: ([0] * len(items), len(items)),
        lambda fn, items, key: ([fn(x) for x in items], 1),
        lambda fn, items, key: ([fn(x) for x in reversed(items)][::-1], len(items)),
        lambda fn, items, key: ([fn(x) for x in items], True),
    ]
    for run in bad:
        try:
            counter_test("bad", run, abs, [1, 2, 3], None, [1, 2, 3], 3)
        except AssertionError:
            continue
        raise AssertionError("bad evaluation escaped validation")
    tied = []
    for i in range(18):
        j = i % 2
        results = {m: [(210244, 377427)[j], 0] for m in FIXED}
        results["A"] = [(776343, 1314432)[j], 0]
        results["B"] = [(859173, 1187712)[j], 0]
        tied.append({"case": str(i), "rounds": [{"results": results}]})
    require(summarize(tied, ["A", "B"])["top"] == "A", "exact tie")
    print("PASS fresh inputs, work counts, order, statistics and negative controls")


if __name__ == "__main__":
    main()
