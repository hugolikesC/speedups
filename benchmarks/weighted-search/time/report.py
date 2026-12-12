#!/usr/bin/env python3
"""Verify and render a saved timing record. Does not open Git or run timings."""
from argparse import ArgumentParser
from fractions import Fraction
import json
from pathlib import Path
from statistics import median

from bench import (CAP, CYCLES, FREE_SETUP, METHODS, ORDERED, PLAN_DIGEST, SEED,
                   SOLOS, completions, require, schedule)


def verify(raw):
    require((raw["schema"], raw["seed"], raw["cycles"]) == (1, SEED, CYCLES), "timing design")
    data = raw["data"]
    require(data["sources"]["PLAN.md"] == PLAN_DIGEST, "plan hash")
    costs, queries, orders = data["costs"], data["queries"], data["orders"]
    require(len(queries) == 32 and len(costs) == 338 and set(orders) == set(ORDERED), "inventory")
    require(sum(costs) == 2509154 and data["packed_bytes"] == sum(costs)+len(costs)-1,
            "byte lengths")
    require(all(sorted(v) == list(range(len(costs))) for v in orders.values()), "permutation")
    ends = {m: completions(costs, order) for m, order in orders.items()}
    natural = ends["natural"]
    best = [min(ends[m][i] for m in SOLOS) for i in range(len(costs))]
    guarded = ends["guarded"]
    require(orders["earliest"] == sorted(range(len(costs)), key=best.__getitem__), "due order")
    require(Fraction(data["cap"]) == CAP and all(g <= CAP*f for g, f in zip(guarded, natural)),
            "favorite cap")
    require(Fraction(data["factor"]) == max(Fraction(t, d) for t, d in zip(guarded, best)),
            "deterministic ratio")
    for q in queries:
        expected = {m: min((values[i] for i in q["hits"]), default=sum(costs))
                    for m, values in ends.items()}
        require(q["charged"] == expected, "file charge mismatch")
    for phase, name in enumerate(("setup", "sweeps", "lookups")):
        runs = raw[name]
        require(len(runs) == len(METHODS)*CYCLES, "sample size")
        for run, (order, ids) in zip(runs, schedule(phase)):
            require(run["order"] == order and set(run["ns"]) == set(METHODS), "method order")
            if phase:
                require(run["queries"] == ids, "query order")
            else:
                require(type(run["metadata_ns"]) is int and run["metadata_ns"] > 0,
                        "metadata setup")
            for m, value in run["ns"].items():
                if not phase and m in FREE_SETUP:
                    require(value is None, "unexpected setup")
                    continue
                samples = value if phase == 2 else [value]
                require(len(samples) == (32 if phase == 2 else 1)
                        and all(type(x) is int and x > 0 for x in samples), "sample shape")


def winners(names, values):
    best = min(values[m] for m in names)
    return ", ".join(f"`{m}`" for m in names if values[m] == best)


def counts(pairs):
    sample = list(pairs)
    return tuple(sum(test(x, y) for x, y in sample)
                 for test in (lambda x, y: x < y, lambda x, y: x == y, lambda x, y: x > y))


def render(raw):
    verify(raw)
    data = raw["data"]
    rows = data["queries"]
    sweeps = raw["sweeps"]
    costs = {m: sum(q["charged"][m] for q in rows) for m in ORDERED}
    meta = median(t["metadata_ns"] for t in raw["setup"])
    times = {m: median(t["ns"][m] for t in sweeps) for m in METHODS}
    one = {m: [median(t["ns"][m][i] for t in raw["lookups"]) for i in range(32)]
           for m in METHODS}
    faster, tied, slower = counts((t["ns"]["guarded"], t["ns"]["natural"]) for t in sweeps)
    text = [
        "# Guarded search over resident files",
        "",
        f"Guarding path order at 11/10 charged **{costs['guarded']/costs['natural']:.2%}** of "
        f"natural file bytes. Its median 32-query sweep took **{times['guarded']/times['natural']:.2%}** "
        f"of natural wall time. In {len(sweeps)} paired sweeps it finished faster {faster} times, "
        f"tied {tied} times and finished slower {slower} times.",
        "",
        f"The lowest supplied-order median came from {winners(SOLOS, times)}. Across all controls "
        f"the lowest median came from {winners(METHODS, times)}. All probes were known before "
        "this follow-up. Wall times describe this run on resident byte strings. "
        "The byte cap carries no latency guarantee.",
        "",
        f"Measured on {raw['implementation']} {raw['python']}, {raw['system']} {raw['machine']}. "
        f"The [plan](PLAN.md) uses 338 files at `{data['commit']}`. The timed "
        "sweeps include all six misses, UTF-8 encoding and output list creation. "
        "Lower time ratios favor the row method.",
        "",
        "Method | Logical file bytes | Setup µs | Sweep ms | Time / natural",
        "---|---:|---:|---:|---:",
    ]
    for m in METHODS:
        charged = f"{costs[m]:,}" if m in costs else "—"
        setup = "—" if m in FREE_SETUP else f"{median(t['ns'][m] for t in raw['setup'])/1e3:,.2f}"
        text.append(f"{m} | {charged} | {setup} | {times[m]/1e6:.4f} | {times[m]/times['natural']:.4f}")
    text.extend([
        "",
        "Setup assumes the eight ID lists are available. Regenerating them together from "
        f"metadata took a separate median {meta/1e3:,.2f} µs. Guard setup includes the "
        "public solver's unused lottery. Natural and join-per-call reuse the original tuple. "
        f"Joining creates {data['packed_bytes']:,} bytes once for `joined` or during every "
        "`join_now` call. Whole-file charges do not describe these packed searches.",
        "",
        "## Individual lookups",
        "",
        "These are separately timed calls. Counts compare guarded to natural. A ratio "
        "above 1.10 refers to individual wall-time medians, including timer overhead. "
        "Rows in the group table overlap. Tiny differences can reflect measurement noise.",
        "",
        "Group | Probes | Bytes lower / equal / higher | Time lower / equal / higher | Time above 1.10",
        "---|---:|---:|---:|---:",
    ])
    for label, ids in (("All", list(range(32))),
                       ("Hits", [i for i, q in enumerate(rows) if q["hits"]]),
                       ("Misses", [i for i, q in enumerate(rows) if not q["hits"]]),
                       ("Native shift", [i for i, q in enumerate(rows) if q["family"] == "native_shift"])):
        byte_counts = counts((rows[i]["charged"]["guarded"], rows[i]["charged"]["natural"])
                             for i in ids)
        time_counts = counts((one["guarded"][i], one["natural"][i]) for i in ids)
        over = sum(10*one["guarded"][i] > 11*one["natural"][i] for i in ids)
        a, b = (" / ".join(map(str, c)) for c in (byte_counts, time_counts))
        text.append(f"{label} | {len(ids)} | {a} | {b} | {over}")
    discordant = [i for i, q in enumerate(rows)
                  if q["charged"]["guarded"] < q["charged"]["natural"]
                  and one["guarded"][i] > one["natural"][i]]
    text.extend([
        "",
        f"{len(discordant)} probes charged fewer file bytes under the guard and had a higher "
        "median time. The table shows microseconds per lookup for selected methods. "
        "The last column divides guarded time by natural time. "
        "The full raw record includes all methods.",
        "",
        "Query | Hits | Natural B | Guard B | Natural µs | Small µs | Earliest µs | Guard µs | Joined µs | Join now µs | Ratio",
        "---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:",
    ])
    display = ("natural", "small_first", "earliest", "guarded", "joined", "join_now")
    for i, q in enumerate(rows):
        charge = q["charged"]
        values = [q["name"], str(len(q["hits"])), f"{charge['natural']:,}", f"{charge['guarded']:,}"]
        values.extend(f"{one[m][i]/1e3:.3f}" for m in display)
        values.append(f"{one['guarded'][i]/one['natural'][i]:.3f}")
        text.append(" | ".join(values))
    return "\n".join(text)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    print(render(json.loads(parser.parse_args().record.read_bytes())))
