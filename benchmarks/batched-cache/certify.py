"""Reconcile evaluator counts with the two independent work optima."""
import argparse
import json

import measure as m
from measure import require, t

bounds = m.load("A/bounds.py")


def encode(rows):
    seen = {}
    return [[seen.setdefault(x, len(seen)) for x in row] for row in rows]


def history():
    # Only the equality pattern of IDs is required to certify work.
    return {str(seed): {name: encode(rows) for name, _, rows in m.inputs("source", seed)}
            for seed in m.SEEDS}


def patterns(stage, seed):
    if stage == "source":
        for name, pattern in m.read("N/equality.json")[str(seed)].items():
            require(encode(pattern) == pattern, "canonical source ID order")
            yield name, [[str(x) for x in row] for row in pattern]
    else:
        for name, _, rows in m.inputs(stage, seed):
            yield name, rows


def verify_case(k, name, rows, case):
    require(case["name"] == name and case["frames"] == len(rows), "case")
    start = ()
    direct = lru = compulsory = scratch = 0
    peak = width = separate = 0
    for ids in rows:
        proof = bounds.frame(ids, k, start)
        require(bounds.lower_bound(ids, k, proof.points, start) == proof.work.compulsory,
                "strict certificate")
        require(len(set(ids).difference(start)) == proof.work.scratch, "scratch certificate")
        direct += proof.work.direct
        lru += proof.work.lru
        compulsory += proof.work.compulsory
        scratch += proof.work.scratch
        peak = max(peak, len(set(ids).union(start)))
        width = max(width, proof.width)
        separate += proof.width > k
        start = proof.end
    w = {key: pair[0] for key, pair in case["work"].items()}
    require(direct == w["direct"] == case["outputs"], "references")
    require(lru == w["lru"] == w["ordered"], "built-in LRU")
    require(scratch == w["scratch"], "minimum for scratch")
    for key in "BC":
        require(key not in w or w[key] == scratch, "scratch policy " + key)
    for key in "DER":
        require(key not in w or compulsory <= w[key] <= lru, "strict policy " + key)
    require("E" not in w or w["E"] == compulsory, "minimum for compulsory admission")
    return len(rows), direct, lru, compulsory, scratch, separate, width, peak


def main():
    print("""# Are the observed call counts optimal?

[Full proof](A/README.md). Direct, ordinary LRU, the minimum with
compulsory admission and the minimum with batch scratch all start cold.
Every boundary retains the exact ordinary LRU state. Each total sums both
seeds, and every single workload and seed is also listed. Each compulsory
bound is certified by positions that overload the available slots.

Split counts batches where the two minima differ. Width is the largest
overlap of live reuse intervals plus the current request for that batch,
computed from its incoming cache. It diagnoses whether compulsory service
can attain the batch-scratch count at the given K. Peak counts distinct
IDs in the union of the incoming cache and requests. It describes scratch
space in reusable answers and excludes caller-owned lists. For totals,
both Width and Peak are maxima.

Each recording is checked against these bounds. The [source pattern](N/equality.json)
retains only first-occurrence numbers to allow offline replay without Git.
""")
    t.table("Stage", "K", "Seed", "Case", "Lists", "Direct", "LRU", "Compulsory", "Scratch",
            "Split", "Width", "Peak")
    for stage in m.STAGES:
        series = {seed: list(patterns(stage, seed)) for seed in m.SEEDS}
        for k in m.CAPS:
            lines = []
            for tag in t.VERSIONS:
                _, recs = t.load(m.HERE, f"{stage}-{k}", tag, m.SEEDS, m.verify)
                for record in recs:
                    seed = record["seed"]
                    for (name, rows), case in zip(series[seed], record["cases"], strict=True):
                        data = verify_case(k, name, rows, case)
                        if tag == "315":
                            lines.append((seed, name, *data))
            totals = [sum(line[i] for line in lines) for i in range(2, 8)]
            totals += [max(line[i] for line in lines) for i in (8, 9)]
            t.row(stage, k, "Both", "All", *totals)
            for row in lines:
                t.row(stage, k, *row)
    print("\n[Measurements](RESULTS.md) · [Methods and assumptions](README.md)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--history", action="store_true")
    group.add_argument("--verify-history", action="store_true")
    args = parser.parse_args()
    if args.history:
        print(json.dumps(history(), separators=(",", ":")))
    elif args.verify_history:
        require(m.read("N/equality.json") == history(), "source patterns changed")
        print("Both source patterns matched the public history.")
    else:
        main()
