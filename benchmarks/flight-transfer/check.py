"""Recompute statistics from saved timings without running the benchmark."""
import json
from collections import Counter
from pathlib import Path
from statistics import median

from transfer import waves


def check(filename):
    data = json.loads(Path(__file__).with_name(filename).read_text(encoding="utf-8"))
    pilot, cases = data["pilot_us"], data["cases"]
    assert data["workers"] == 2 and data["repeat"] == 7 and len(cases) == 10
    costs = [median(pilot[k]["pool"]) / 64 for k in ("large", "small")]
    assert costs == data["price_us"]
    correct = {"weighted_net_us": 0, "lane_net_us": 0}
    comparisons = 0
    for name, row in cases.items():
        batch = waves(name)
        all_keys = [k for w in batch for k in w]
        distinct = [k for w in batch for k in set(w)]
        assert len(batch) == 4 and all(len(w) == 16 for w in batch)
        if name != "unique":
            assert Counter(all_keys) == {k: 4 for k in range(16)}
        for category, keys in (("all", all_keys), ("per_wave", distinct),
                               ("retained", set(all_keys))):
            small = sum(k % 2 for k in keys)
            assert row["sql_calls"][category] == [len(keys) - small, small]
        samples = row["samples_us"]
        for m, values in samples.items():
            assert len(values) == 7 and min(values) > 0
            assert row["median_us"][m] == median(values)
            gains = [a - b for a, b in zip(samples["pool"], values)]
            assert row["wins"][m] == sum(x > 0 for x in gains)
            assert row["median_net_us"][m] == round(median(gains), 3)

        # For two workers the pending load difference evolves by subtraction.
        # The finish time equals half the total work plus half that difference.
        weighted = balanced = 0
        for wave in batch:
            for sign, keys in ((1, wave), (-1, dict.fromkeys(wave))):
                gap = 0
                for k in keys:
                    duration = costs[k % 2]
                    weighted += sign * duration
                    gap = abs(gap - duration)
                balanced += sign * gap
        for m in ("join", "batch"):
            pairs = zip(pilot["mixed"][m], pilot["mixed"]["pool"])
            penalty = median(x - y for x, y in pairs)
            assert penalty == data["penalty_us"][m]
            for field, saving in zip(correct, (weighted, weighted + balanced)):
                predicted = row[field][m]
                assert abs(predicted - (saving - penalty)) <= 0.00051
                correct[field] += (predicted > 0) == (row["median_net_us"][m] > 0)
            comparisons += 1
    times = cases["H24"]["median_us"]
    print(f"{filename}  H24 pool/join {times['pool']/times['join']:.2f}x  "
          f"weighted {correct['weighted_net_us']}/{comparisons}  "
          f"two workers {correct['lane_net_us']}/{comparisons}")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so assertions are active.")
    for file in ("large.json", "small.json", "repeat.json"):
        check(file)
