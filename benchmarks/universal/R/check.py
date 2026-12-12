"""Small synthetic timing tables with independently calculable answers."""
from copy import deepcopy
from fractions import Fraction
from itertools import product
import json
from math import isclose
import random
from statistics import median

if __package__:
    from .stats import summarize
else:
    from stats import summarize


def summaries():
    cases = {
        "a": {"direct": [4], "index": [12], "x": [8], "y": [4]},
        "b": {"direct": [15, 17], "index": [7, 9], "x": [3, 5], "y": [7, 9]},
        "c": {"direct": [10, 11, 9], "index": [8, 9, 7], "x": [8, 6, 10], "y": [5, 4, 6]},
    }
    original, rng = deepcopy(cases), random.getstate()
    out = summarize(cases, ["direct", "index"], ["x", "y"])
    assert original == cases and rng == random.getstate()
    assert json.loads(json.dumps(out, allow_nan=False)) == out
    permuted = {k: dict(reversed(v.items())) for k, v in reversed(cases.items())}
    assert out == summarize(permuted, ["direct", "index"], ["y", "x"])
    assert out["sum_of_medians_ns"] == {"direct": 30, "index": 28, "x": 20, "y": 17}
    assert out["strongest_fixed"] == "index" and out["best_per_case_sum_ns"] == 20
    assert out["cases"]["a"]["ratios"]["x"] == {
        "direct": 0.5, "strongest_fixed": 1.5, "best_per_case": 0.5,
    }
    x = out["candidates"]["x"]
    assert x["direct"]["sum_ratio"] == 1.5 and x["direct"]["median_ratio"] == 1.25
    assert isclose(x["direct"]["geomean_ratio"], 2.5 ** (1 / 3))
    assert x["strongest_fixed"]["sum_ratio"] == 1.4
    assert x["best_per_case"]["sum_ratio"] == 1
    assert x["best_per_case"]["loss_cases"] == ["a"]
    assert x["best_per_case"]["worst_ratio"] == 0.5
    assert x["best_per_case"]["worst_case"] == "a"
    assert [x["best_per_case"][k] for k in ("wins", "ties", "losses")] == [1, 1, 1]


def paired_draws():
    data = {"a": {"direct": [2, 4, 100], "same": [1, 2, 50],
                  "reversed": [50, 2, 1], "mixed": [2, 50, 1]}}
    names = ["same", "reversed", "mixed"]
    out = summarize(data, ["direct"], names)
    # Enumerate all 27 paired draws. The mixed round ratios have median 1,
    # whereas the ratio of the two timing medians is 2.
    for name in names:
        b, c = data["a"]["direct"], data["a"][name]
        ratios = sorted(Fraction(median(b[i] for i in ix), median(c[i] for i in ix))
                        for ix in product(range(3), repeat=3))
        rec = out["candidates"][name]["direct"]
        assert rec["median_ratio"] == 2
        ends = [float(ratios[0]), float(ratios[-1])]
        assert rec["ci95"]["median_ratio"] == ends
        assert out["cases"]["a"]["ratio_ci95"][name]["direct"] == ends

    data = {
        "a": {"direct": [5] * 3, "index": [1, 8, 8], "x": [4] * 3},
        "b": {"direct": [5] * 3, "index": [6] * 3, "x": [4] * 3},
    }
    out = summarize(data, ["direct", "index"], ["x"])
    # In 7 of 27 possible draws, the first case's index median is 1.
    # Then its suite total is 7, while an oracle switching per case needs 6.
    x = out["candidates"]["x"]
    assert out["strongest_fixed"] == "direct"
    assert out["sum_of_medians_ns_ci95"] == {"direct": [10, 10], "index": [7, 14], "x": [8, 8]}
    assert out["best_per_case_sum_ns_ci95"] == [6, 10]
    assert x["direct"]["ci95"]["sum_ratio"] == [1.25, 1.25]
    assert x["strongest_fixed"]["ci95"]["sum_ratio"] == [7 / 8, 1.25]
    assert x["best_per_case"]["ci95"]["sum_ratio"] == [6 / 8, 1.25]
    meta = out["bootstrap"]
    rng = random.Random(meta["seed"])
    chosen = 0
    for _ in range(meta["draws"]):
        a = [rng.choice((1, 8, 8)) for _ in range(3)]
        b = [rng.choice((6, 6, 6)) for _ in range(3)]
        chosen += median(a) + median(b) < 10
    assert meta["strongest_fixed_picks"] == {"index": chosen, "direct": meta["draws"] - chosen}

    # Choosing the fastest baseline in each individual round would yield 0.25.
    data = {"a": {"direct": [1, 8, 8], "index": [8, 1, 8], "x": [4] * 3}}
    out = summarize(data, ["direct", "index"], ["x"])
    assert out["candidates"]["x"]["best_per_case"]["sum_ratio"] == 2

    # Shared indices across cases would put the endpoints at 2 and 4.25.
    data = {"a": {"direct": [1, 4, 16], "x": [2] * 3},
            "b": {"direct": [16, 4, 1], "x": [2] * 3}}
    rec = summarize(data, ["direct"], ["x"])["candidates"]["x"]["direct"]
    assert rec["ci95"]["sum_ratio"] == [0.5, 8]


def precision():
    s = 2**49
    pairs = [(11 * s + 1, 10 * s + 1), (11 * s, 10 * s), (11 * s + 10, 10 * s + 9)]
    assert all(b / c == 1.1 for b, c in pairs)
    samples = {str(i): {"direct": [b], "x": [c], "index": [b]}
               for i, (b, c) in enumerate(pairs + [(c, b) for b, c in pairs])}
    out = summarize(samples, ["direct", "index"], ["x"])
    assert out["strongest_fixed_ties"] == ["direct", "index"]
    assert out["strongest_fixed"] == "direct"
    rec = out["candidates"]["x"]["direct"]
    assert rec["wins_gt_10pct"] == rec["losses_gt_10pct"] == 1
    assert rec["wins"] == rec["losses"] == 3
    data = {"a": {"direct": [1, 1.5], "x": [10, 10]},
            "b": {"direct": [2], "x": [10]}}
    assert summarize(data, ["direct"], ["x"])["cases"]["a"]["median_ns"]["direct"] == 1.25
    data["a"] = {"direct": [1], "x": [10]}
    rec = summarize(data, ["direct"], ["x"])["candidates"]["x"]["direct"]
    assert rec["median_ratio"] == 0.15 and rec["ci95"]["median_ratio"] == [0.15, 0.15]


def invalid():
    bad = [[], [0], [-1], [True], ["1"], [float("inf")], [float("nan")], [1, 2]]
    args = [({"a": {"direct": [1], "x": v}}, ["direct"], ["x"]) for v in bad]
    args.extend([({}, ["direct"], ["x"]), ({"a": {}}, ["direct"], ["x"]),
                 ({"a": {"direct": [1]}}, ["direct"], ["direct"]),
                 ({"a": {"x": [1]}}, ["x"], [])])
    for values in args:
        try:
            summarize(*values)
        except ValueError:
            continue
        raise AssertionError(values)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run checks without -O")
    summaries()
    paired_draws()
    precision()
    invalid()
    print("Timing summaries, paired draws, exact boundaries and input checks passed")
