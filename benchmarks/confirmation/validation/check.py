"""Synthetic cross-checks. No workloads or timings are needed."""
from copy import deepcopy
from decimal import localcontext
import json
from math import isclose, sqrt
from pathlib import Path
import subprocess
import sys

from audit import audit, audit_many


FIXED = ["direct", "tight", "grouped", "cached", "onepass", "bulk", "compact"]


def check(ok):
    if not ok:
        raise AssertionError("audit check failed")


def fails(fn, message):
    try:
        fn()
    except ValueError as exc:
        check(message in str(exc))
    else:
        raise AssertionError(f"accepted invalid input, expected {message!r}")


def example(candidates=("Z", "A")):
    # Alternate increasing and decreasing offsets, then reflect and rotate.
    # This also exercises the odd method count used by the full trial.
    methods = FIXED + ["package"] + list(candidates)
    m = len(methods)
    pattern = [0] + [(i+1)//2 if i % 2 else -(i//2) for i in range(1, m)]
    orders = [[methods[(j+k) % m] for j in seq]
              for seq in (pattern, pattern[::-1]) for k in range(m)]
    cases = []
    for name, medians in (
        ("first", [55, 50, 44, 110, 80, 200, 60, 10, 40, 44]),
        ("second:case", [180, 360, 500, 100, 300, 400, 500, 20, 101.5, 100]),
    ):
        rounds = []
        for i, order in enumerate(orders):
            results = {}
            for k, method in enumerate(methods):
                target = medians[k] if k < len(medians) else 1000
                ns = int(target) if i < m else int(2*target)-int(target)
                if method in ("direct", "tight"):
                    calls = 10
                elif method in ("grouped", "onepass", "bulk", "compact"):
                    calls = 3
                else:
                    calls = 3 + i % 8
                results[method] = [ns, calls]
            rounds.append({"order": order.copy(), "results": results})
        cases.append({"name": name, "n": 10, "keys": 3, "rounds": rounds})
    return {"methods": methods, "controls": FIXED.copy(), "candidates": list(candidates),
            "reference": "package", "cases": cases}


def positive():
    data = example()
    old = deepcopy(data)
    result = audit(data)
    check(data == old and json.loads(json.dumps(result, allow_nan=False)) == result)
    check(result["ranking"] == ["Z", "A"] and result["winner"] == "Z")
    check(result["best_single_control"] == "direct" and result["best_total_control"] == "cached")
    check(result["total_direct_ns"] == 230 and result["total_control_ns"] == 144)
    check(set(result["methods"]) == set(data["methods"]))
    first, second = result["cases"]
    check(first["direct"] == "tight" and second["direct"] == "direct")
    check(first["control"] == "grouped" and second["control"] == "cached")
    check(first["call_range"]["cached"] == [3, 10])
    check("Z" in first["beats_control"] and "Z" not in first["beats_control_gt10"])
    check("Z" in first["beats_direct_gt10"] and "Z" in second["beats_direct"])
    check(second["median_ns"]["Z"] == 101.5 and second["median_ns_x2"]["Z"] == 203)
    z = result["methods"]["Z"]
    check(z["total_ns"] == 141.5 and z["total_ns_x2"] == 283)
    c, d = z["vs_control"], z["vs_direct"]
    check(c["wins"] == 1 and c["wins_gt10"] == c["ties"] == 0)
    check(d["wins"] == d["wins_gt10"] == 2)
    check(c["worst_case"] == "second:case")
    check(c["worst_ratio"] == 200/203 and c["worst_slowdown"] == 203/200)
    check(c["ratio_of_totals"] == 288/283)
    check(isclose(c["geomean"], sqrt(4400/4060), rel_tol=1e-15))
    check(isclose(d["geomean"], sqrt(9000/4060), rel_tol=1e-15))
    check(result["methods"]["A"]["vs_control"]["ties"] == 2)
    check(result["methods"]["package"]["vs_control"]["wins"] == 2)
    check(audit(example("EFCKLMT"))["n_cases"] == 2)
    check(audit(example("X"))["winner"] == "X")
    empty = example()
    empty["cases"][0].update(n=0, keys=0)
    for row in empty["cases"][0]["rounds"]:
        for timing in row["results"].values():
            timing[1] = 0
    check(audit(empty)["cases"][0]["call_range"]["direct"] == [0, 0])

    # Swap the two candidates on seed two. Their pooled products tie exactly.
    other = example()
    other["cases"].reverse()
    other["methods"].reverse()
    for case in other["cases"]:
        for row in case["rounds"]:
            pair = row["results"]
            pair["A"], pair["Z"] = pair["Z"], pair["A"]
    pooled = audit_many([data, other])
    check(pooled["winner"] == "A" and pooled["ranking"] == ["A", "Z"])
    check(pooled["runs"] == 2 and pooled["n_cases"] == 4)
    check(pooled["methods"]["A"]["total_ns"] == 285.5)
    check([r["name"] for r in pooled["cases"]] ==
          ["1:first", "1:second:case", "2:second:case", "2:first"])
    check(pooled["methods"]["A"]["vs_control"]["worst_case"] == "2:second:case")

    # Quantities too close to rank by rounded binary floating point.
    large = example()
    p = 10**30
    for case in large["cases"]:
        for i, row in enumerate(case["rounds"]):
            for k, pair in row["results"].items():
                pair[0] = p + (k == "A" and i >= 10)
    with localcontext() as ctx:
        ctx.prec = 3
        score = audit(large)
    check(score["winner"] == "Z")
    check(score["cases"][0]["median_ns"]["A"] == f"{p}.5")
    check(score["methods"]["A"]["vs_control"]["geomean"] == 1.0)
    check(score["methods"]["A"]["vs_control"]["worst_case"] == "first")
    check(score["methods"]["A"]["vs_control"]["wins"] == 0)
    check(score["methods"]["A"]["vs_control"]["ties"] == 0)
    for row in large["cases"][0]["rounds"]:
        row["results"]["A"][0] = 10**400
    json.dumps(audit(large), allow_nan=False)


def negative():
    raw = example()

    def bad(path, value, reason):
        obj = deepcopy(raw)
        node = obj
        for part in path[:-1]:
            node = node[part]
        node[path[-1]] = value
        fails(lambda: audit(obj), reason)

    bad(["methods"], raw["methods"] + ["X"], "partition")
    bad(["reference"], "Z", "package")
    bad(["controls"], [*FIXED[1:], FIXED[0]], "controls")
    bad(["controls"], [*FIXED[:6], "wrong"], "controls")
    bad(["candidates"], ["direct", "A"], "duplicate")
    bad(["candidates"], ["Z", "Z"], "duplicate")
    bad(["cases"], [], "nonempty")
    bad(["cases", 0, "name"], "second:case", "duplicate")
    bad(["cases", 0, "n"], True, "invalid n")
    bad(["cases", 0, "keys"], 11, "invalid n")
    bad(["cases", 0, "keys"], 0, "invalid n")
    rows = raw["cases"][0]["rounds"]
    bad(["cases", 0, "rounds"], rows[:-1], "exactly")
    path = ["cases", 0, "rounds", 0]
    bad(path + ["order"], ["Z"]*10, "duplicate")
    bad(path + ["order"], rows[0]["order"][:-1], "permutation")
    bad(path + ["order"], rows[1]["order"], "position")
    bad(path + ["results"], {}, "result names")
    for pair in ([True, 5], [20.0, 5], [11, False], [4], [1, 4, 8], None):
        bad(path + ["results", "Z"], pair, "integers")
    for t in (0, -1):
        bad(path + ["results", "A", 0], t, "positive")
    for k in raw["methods"]:
        for calls in (2, 11):
            bad(path + ["results", k, 1], calls, "calls outside")
    for k in ("direct", "tight", "grouped", "onepass", "bulk", "compact"):
        bad(path + ["results", k, 1], 5, "calls outside")
    # A common column swap preserves every position count but spoils neighbors.
    changed = example()
    for row in changed["cases"][0]["rounds"]:
        order = row["order"]
        order[0], order[1] = order[1], order[0]
    fails(lambda: audit(changed), "adjacent pair")
    fails(lambda: audit_many([]), "nonempty")
    fails(lambda: audit_many([raw, example("Y")]), "different methods")
    other = example()
    other["cases"][0]["name"] = "another"
    fails(lambda: audit_many([raw, other]), "different case names")


def command_line():
    def cli(text):
        return subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("audit.py")), "-"],
                              input=text, text=True, capture_output=True, check=False)
    valid = cli(json.dumps(example()))
    check(valid.returncode == 0 and json.loads(valid.stdout) == audit(example()))
    invalid = cli('{"a":{"ns":1,"ns":2}}')
    check(invalid.returncode != 0 and "duplicate JSON key" in invalid.stderr)
    check(cli('{"a":NaN}').returncode != 0)


if __name__ == "__main__":
    positive()
    negative()
    command_line()
    print("OK. Exact ranking, thresholds, pooling, balance, schema and CLI checks passed.")
