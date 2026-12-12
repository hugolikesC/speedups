"""Rebuild summary tables from all fresh and familiar batch comparisons."""
import drive as d
from drive import m, t, require


def groups():
    seen = {}
    for stage in d.STAGES:
        for k in m.CAPS:
            for tag in t.VERSIONS:
                files, runs = t.load(d.HERE, f"{stage}-{k}", tag, d.SEEDS, d.verify)
                g = t.comparison(files, runs, controls=d.CONTROLS)
                g.update(stage=stage, k=k)
                for seed, case in g["records"]:
                    key = stage, seed, case["name"]
                    info = case["frames"], case["outputs"], case["answer_sha256"]
                    require(info == seen.setdefault(key, info), "inconsistent input")
                yield g


def ratio(x, y):
    return f"{x/y:.4f}"


def counts(x):
    w, ties, size = x["wins"], x["ties"], x["observations"]
    return f"{w}/{ties}/{size - w - ties}"


def overview(data):
    t.table("Suite", "K", "Python", "Cases × seeds", "Direct ms", "LRU ms", "Larger ms",
            "Unlimited ms", "Chain ms", "Larger / chain", "Larger GM", "Larger W/T/L",
            "LRU / chain", "Direct / chain", "Best / chain")
    for g in data:
        values, times = g["totals"], g["times"]
        score = t.score(times["larger"], times["chain"])
        t.row(g["stage"], g["k"], g["version"], len(g["records"]),
              *(t.ms(values[k]) for k in d.METHODS), ratio(values["larger"], values["chain"]),
              f"{score['geomean']:.4f}", counts(score),
              ratio(values["lru"], values["chain"]), ratio(values["direct"], values["chain"]),
              ratio(sum(g["baselines"]["Best"]), values["chain"]))
    print()


def capacities(data):
    print("""## Capacity and evaluations

P is peak temporary capacity in answers for each stream. Required is
the minimum positive fixed LRU size that makes at most as many calls
as chain overall. This can be smaller than the size needed to avoid
every miss chain avoids. Preserve is the least size that preserves all
of its hits, allowing zero when there are no hits to preserve. The last
column counts streams where preserving every hit needs more room than
matching the number of calls. Counts include both seeds and agree on
all interpreters, so each set of requests appears once here.
""")
    t.table("Suite", "K", "Streams", "P range", "Required range", "Required ≤ K", "Direct",
            "LRU", "Larger", "Unlimited", "Chain", "Preserve range", "Preserve > required")

    def span(items):
        return f"{min(items)}–{max(items)}"

    seen = {}
    for g in data:
        k = g["k"]
        peaks = [x["peak"] for _, x in g["records"]]
        required = [x["required"] for _, x in g["records"]]
        preserve = [x["preserve"] for _, x in g["records"]]
        signature = peaks, required, preserve, g["work"]
        key = g["stage"], k
        if key in seen:
            require(seen[key] == signature, "work changed across interpreters")
            continue
        seen[key] = signature
        t.row(g["stage"], k, len(peaks), span(peaks), span(required),
              sum(r <= k for r in required), *(g["work"][name][0] for name in d.METHODS),
              span(preserve), sum(p > r for p, r in zip(preserve, required, strict=True)))
    print()


def details(g):
    print(f"## {g['stage'].capitalize()}, {g['k']} persistent entries, CPython {g['version']}\n")
    print("Raw observations for " + " and ".join(
        f"[{s}]({f})" for s, f in zip(g["seeds"], g["files"], strict=True)) + ".\n")
    t.table("Comparison", "ms", "Ratio to chain", "GM", "Chain W/T/L", "Chain gain >10%",
            "Slowest chain / comparison")
    times = g["times"]
    for key, ns in [(q, times[q]) for q in d.METHODS] + [("Best", g["baselines"]["Best"])]:
        score = t.score(ns, times["chain"])
        t.row(key, t.ms(sum(ns)), ratio(sum(ns), sum(times["chain"])),
              f"{score['geomean']:.4f}", counts(score), score["wins_gt10"],
              f"{1/score['worst']:.4f}")
    print()
    t.table("Seed and stream", "Lists", "Requests", "Unique", "P", "Required", "Preserve", "LRU calls",
            "Larger calls", "Chain calls", "Direct ms", "LRU ms", "Larger ms", "Unlimited ms",
            "Chain ms", "Larger / chain", "Best")
    for i, (seed, c) in enumerate(g["records"]):
        work = c["work"]
        t.row(f"{seed} {c['name']}", c["frames"], c["outputs"], work["direct"][1], c["peak"],
              c["required"], c["preserve"], *(work[q][0] for q in ("lru", "larger", "chain")),
              *(t.ms(times[q][i]) for q in d.METHODS), ratio(times["larger"][i], times["chain"][i]),
              g["names"]["Best"][i])
    print()


def main():
    data = list(groups())
    print("""# Chain against a larger ordinary cache

[Locked comparison](PLAN.md) · [Reproduction](README.md)

**Primary comparison** is Larger / chain on the first row. Apps are
new tasks. Familiar reuses earlier application generators with fresh
seeds. Each time is the sum of per-stream medians over two seeds.
The same machine served all tests. Each ratio divides comparison
time by chain time. Above one favors chain.

Direct evaluates every request. LRU has the same persistent capacity K
as chain. Larger uses the peak number of reusable answers P that chain
could hold at any moment in that stream. We give it P permanent slots from
the start. Unlimited keeps every ID. Best picks the fastest of Direct, LRU
and Larger for each observation, with hindsight. P counts entries. It does
not equate permanent storage, allocation overhead or bytes.

GM takes the geometric mean of paired ratios. W/T/L counts chain wins,
exact ties and losses. The gain column counts ratios above 1.10.
The slowest column reports the largest reverse ratio. Timing excludes
input construction, module loading, compilation and verification. Each
timed call starts with an empty cache and produces all ordered lists.
""")
    overview(data)
    capacities(data)
    for g in data:
        details(g)
    print("[All methods and limitations](README.md)")


if __name__ == "__main__":
    main()
