"""Verify the precommitted batch study and recompute its tables from raw trials."""
from copy import deepcopy
import sys

import measure as m
from measure import require, t


def groups():
    previous, work = {}, {}
    for stage in m.STAGES:
        for k in m.CAPS:
            for tag in t.VERSIONS:
                paths, runs = t.load(m.HERE, f"{stage}-{k}", tag, m.SEEDS, m.verify)
                g = t.comparison(paths, runs, controls=m.SIMPLE)
                g.update(stage=stage, k=k)
                for seed, c in g["records"]:
                    key = seed, c["name"]
                    observed = (c["frames"], c["outputs"], c["answer_sha256"])
                    require(observed == previous.setdefault(key, observed), "workload drift")
                    fixed = {q: w for q, w in c["work"].items() if q != "F"}
                    require(fixed == work.setdefault((key, k), fixed), "fixed call count drift")
                yield g


def summary(data, focus):
    t.table("Suite", "K", "Python", "Observations", "Direct ms", "LRU ms", "Best ms",
            f"{focus} ms", "Direct ratio", "LRU ratio", "Best ratio", "LRU GM", "LRU W/T/L")
    for g in data:
        sums = g["totals"]
        base = sums[focus]
        best = sum(g["baselines"]["Best"])
        score = t.score(g["times"]["lru"], g["times"][focus])
        t.row(g["stage"], g["k"], g["version"], len(g["records"]), t.ms(sums["direct"]),
              t.ms(sums["lru"]), t.ms(best), t.ms(base), f"{sums['direct']/base:.4f}",
              f"{sums['lru']/base:.4f}", f"{best/base:.4f}", f"{score['geomean']:.4f}",
              counts(score))
    print()


def counts(s):
    w, ties = s["wins"], s["ties"]
    return f"{w}/{ties}/{s['observations']-w-ties}"


def detail(g, focus):
    print(f"## {g['stage'].capitalize()}, {g['k']} entries, CPython {g['version']}\n")
    print("Raw timings for " + " and ".join(f"[{s}]({f})" for s, f in zip(g["seeds"], g["files"]))
          + ".\n")
    fields = ["Method", "Total ms", "Calls"]
    refs = {"LRU": g["times"]["lru"], **g["baselines"]}
    for ref in refs:
        fields.extend((f"{ref} ratio", f"{ref} GM", "W/T/L", ">10%", "Worst"))
    t.table(*fields)
    for key, times in g["times"].items():
        line = [key, t.ms(sum(times)), g["work"][key][0]]
        for baseline in refs.values():
            s = t.score(baseline, times)
            line.extend((f"{sum(baseline)/sum(times):.4f}", f"{s['geomean']:.4f}",
                         counts(s), s["wins_gt10"], f"{1/s['worst']:.3f}"))
        t.row(*line)
    print()
    others = [k for k in g["times"] if k not in ("lru", "direct", focus)]
    t.table("Seed and case", "Lists", "Outputs", "IDs", "LRU calls", f"{focus} calls",
            "Direct ms", "LRU ms", f"{focus} ms", "LRU ratio", "Best", "Best ms",
            *(f"{k} ms" for k in others))
    for i, (seed, c) in enumerate(g["records"]):
        w = c["work"]
        times = {k: v[i] for k, v in g["times"].items()}
        best = g["names"]["Best"][i]
        t.row(f"{seed} {c['name']}", c["frames"], c["outputs"], w["direct"][1], w["lru"][0],
              w[focus][0], t.ms(times["direct"]), t.ms(times["lru"]), t.ms(times[focus]),
              f"{times['lru']/times[focus]:.4f}", best, t.ms(times[best]),
              *(t.ms(times[k]) for k in others))
    print()


def negative():
    original = m.read("apps-16-315-131047.json")
    m.verify(original)
    for path, val, rehash in (
        (("cases", 0, "rounds", 0, "order"), [], True),
        (("cases", 0, "rounds", 0, "ns", "lru"), True, True),
        (("cases", 0, "rounds", 1, "ns", "lru"), 149, False),
        (("cases", 0, "work", "ordered", 0), -1, True),
        (("cases", 1, "outputs"), 0, True),
        (("cases", 1, "answer_sha256"), "foo", True),
        (("methods", 0), "lru", True),
        (("sources", "controls.py"), "0"*64, True),
        (("stage",), "apps-32", True),
    ):
        data = deepcopy(original)
        node = data
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = val
        if rehash:
            data["sha256"] = m.signature(data)
        try:
            m.verify(data)
        except ValueError:
            continue
        raise AssertionError(f"accepted invalid data at {path}")
    print("Rejected nine deliberately changed records.")


def definitions():
    print("""Direct calls the function for every position. LRU is functools.lru_cache.
Best chooses the fastest of Direct, LRU and explicit OrderedDict LRU separately
for each observation with hindsight. Each observation is one complete stream
at one seed. Each time is its median or the sum of these medians. Ratios
divide the comparison time by the indicated method's time. Larger than one
favors the method. GM is the geometric mean of individual ratios.

W/T/L counts wins, exact ties and losses. The next column counts ratios
strictly greater than 1.10. Worst gives the largest method time divided by
the comparison time. Calls are counted separately from timing. The IDs column counts
distinct keys over the whole stream. Both seeds use related inputs.
""")


def main():
    data = list(groups())
    print("""# Bounded reuse over complete lists

The [plan](PLAN.md) specifies the first row as the primary comparison.
[Lifetime checks](AUDIT.md) qualify the memory claim. The original
scratch generator can retain the previous output list while suspended.
F uses its own measured costs. Its separate instrumented pass may follow
a different path than a timed call. The measurements collect all outputs.
Only K answers remain available
for reuse between lists. Batch scratch may use more space within a list.
""")
    definitions()
    summary(data, m.FOCUS)
    for g in data:
        detail(g, m.FOCUS)
    print("[Reproduction and interpretation](README.md)")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        negative()
    else:
        require(len(sys.argv) == 1, "expected --check or no arguments")
        main()
