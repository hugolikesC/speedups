"""Independent JSON-only check of a three-predicate filter study."""
import argparse
import json
import re
from fractions import Fraction
from hashlib import sha256
from itertools import permutations
from math import isclose, prod
from pathlib import Path
from random import Random
from statistics import geometric_mean, median

FIXED = ["".join(p) for p in permutations("123")]


def need(ok, message):
    if not ok:
        raise ValueError(message)


def parse(blob, *, lock=False):
    def unique(pairs):
        d = dict(pairs)
        need(len(d) == len(pairs), "duplicate JSON key")
        return d

    def reject(x):
        raise ValueError("expected integer, got " + x)

    return json.loads(blob, object_pairs_hook=unique, parse_float=float if lock else reject, parse_constant=reject)


def eligible(plan, doc):
    passed, failed, sources = doc["passed"], doc["failed"], doc["sources"]
    need(type(doc["python"]) is str and doc["python"], "screen environment")
    entries = list(plan["entry_points"])
    names = FIXED + ["pilot"] + [k for k in entries if k not in failed]
    need(list(passed) == names and set(failed) <= set(entries), "eligibility partition")
    need(all(isinstance(v, str) and v for v in failed.values()), "missing failure reason")
    need(plan["sources"].items() <= sources.items() and
         all(k + "/order.py" in sources for k in entries) and
         all(re.fullmatch("[a-f0-9]{64}", v) for v in sources.values()), "source pins")
    for k, entry in passed.items():
        need(entry["positions"] == {"batches": 134, "positions": 53794}, "position screen")
        a = entry["aliases"]
        need((a["batches_per_view"], a["positions_per_view"], a["accepted_per_view"],
              a["repeated_callable_batches"]) == (311, 38166, 14097, 21), "alias screen")
        lo, hi = ((81730, 81730) if k in FIXED else
                  (98478, 105009) if k == "pilot" else (66360, 114498))
        for x in (a["alias_calls"], a["slot_calls"]):
            need(type(x) is int and lo <= x <= hi, "screen call count")
    return names


def check_calls(n, m, calls, names):
    need(type(n) is type(m) is int and 0 <= m <= n and n > 0, "size or matches")
    need(set(calls) == set(names), "audit methods")
    for v in calls.values():
        need(type(v) is list and len(v) == 3 and
             all(type(x) is int and m <= x <= n for x in v), "call range")

    # P[S] counts positions passing every slot in the bit mask S.
    P = {0: n, 7: m}
    for order in FIXED:
        mask = 0
        for slot in order:
            j = int(slot) - 1
            count = calls[order][j]
            need(P.setdefault(mask, count) == count, "inconsistent fixed prefixes")
            mask |= 1 << j
    cells = P.copy()
    for bit in (1, 2, 4):
        for s in range(8):
            if not s & bit:
                cells[s] -= cells[s | bit]
    need(min(cells.values()) >= 0, "negative truth cell")
    for k in names[len(FIXED):]:
        for s in range(1, 8):
            capacity = sum(calls[k][j] - m for j in range(3) if s & (1 << j))
            need(capacity >= P[7 ^ s] - m, "insufficient rejection witnesses")

    def possible(i, j, k):
        p = min(n, 96)
        a, b = P[1 << i], P[(1 << i) | (1 << j)]
        t = calls["pilot"]
        x, y = p + a - t[j], p + b - t[k]
        if not (t[i] == n and 0 <= p-x <= n-a and 0 <= x-y <= a-b and 0 <= y <= b):
            return False
        # Conditions with zero sample failures sort last, in slot order.
        if x == p:
            return y == p and m >= p and i < j < k
        if x > y or n - a - P[1 << j] + b > 0:
            return True  # Some sampled row can fail the second condition.
        return j < k and y <= m and p - x <= P[(1 << j) | (1 << k)] - m

    need(any(possible(*order) for order in permutations(range(3))), "pilot prefix")


def check_rounds(rows, names, rng, plan):
    n = len(names)
    need(len(rows) == n * plan["cycles"], "round count")

    def draw():
        deck = list(range(n))
        for j in range(n - 1, 0, -1):
            i = rng.randrange(j + 1)
            deck[i], deck[j] = deck[j], deck[i]
        return deck

    for _ in range(plan["warmups"]):
        draw()
    for start in range(0, len(rows), n):
        block = rows[start:start+n]
        orders = [r["order"] for r in block]
        need(all(len(o) == n and set(o) == set(names) for o in orders) and
             all(len(set(col)) == n for col in zip(*orders)), "position balance")
        base = draw()
        for order, offset, row in zip(orders, draw(), block):
            need(order == [names[base[(j + offset) % n]] for j in range(n)], "seeded order")
            ns = row["ns"]
            need(type(ns) is dict and set(ns) == set(names) and
                 all(type(x) is int and x > 0 for x in ns.values()),
                 "nanoseconds")


def scores(batches, names):
    # Fractions preserve half nanoseconds even beyond binary64 precision.
    return {k: [median([Fraction(r["ns"][k]) for r in rows]) for rows in batches]
            for k in names}


def best(times, keys):
    def ratio(k):
        return prod(a / b for a, b in zip(times["123"], times[k]))
    return min(keys, key=lambda k: (-ratio(k), k))


def comparison(base, target):
    pairs = list(zip(base, target))
    return dict(geomean=geometric_mean(a / b for a, b in pairs),
                sum_ratio=float(sum(base) / sum(target)),
                wins=sum(a > b for a, b in pairs), ties=sum(a == b for a, b in pairs),
                losses=sum(a < b for a, b in pairs))


def verify(blob, read):
    plan, eb = parse(read("plan.json")), read("eligibility.json")
    doc = parse(eb)
    names = eligible(plan, doc)
    groups = {"selection": plan["selection"], "final": plan["final"], "source": "s"}

    def check(data, choice):
        split, seed, cases = data["split"], data["seed"], data["cases"]
        families = groups[split]
        need(data["methods"] == names and data["choice"] == choice, "methods or choice")
        need(data["python"] == doc["python"] and
             all(type(data[k]) is str and data[k] for k in ("python", "os", "machine")), "platform")
        need(type(seed) is int and seed in plan["seeds"] and
             data["hash_seed"] == plan["hash_seed"], "seed")
        pins = {**doc["sources"], "eligibility.json": sha256(eb).hexdigest()}
        if split != "source":
            pins.update({k + "/cases.py": plan["workloads"][k] for k in families})
        need(data["sources"] == pins, "run pins")
        need(len(cases) == len(families) * 3 == len({c["name"] for c in cases}), "case count")
        rng = Random(seed)
        for i, case in enumerate(cases):
            need(case["name"].startswith(families[i // 3].lower() + "-"), "family order")
            check_calls(case["size"], case["matches"], case["audit_calls"], names)
            check_rounds(case["rounds"], names, rng, plan)
        times = scores([c["rounds"] for c in cases], names)
        need(data["top"] == best(times, names[len(FIXED):]), "automatic score")
        return times

    data, chosen = parse(blob), None
    if data["split"] != "selection":
        primary, lock = read("selection.json"), parse(read("selected.json"), lock=True)
        prior = parse(primary)
        need(lock["selection_sha256"] == sha256(primary).hexdigest() and
             prior["split"] == "selection" and prior["seed"] == plan["seeds"][0], "selection lock")
        selection = check(prior, None)
        need(type(lock["seed"]) is int and lock["seed"] == prior["seed"], "selection seed")
        baseline = list(map(min, zip(*(selection[k] for k in FIXED))))
        values = lock["scores"]
        need(set(values) == set(names) - set(FIXED), "selection score names")
        for k, value in values.items():
            expected = comparison(baseline, selection[k])["geomean"]
            need(type(value) in (int, float) and isclose(value, expected, rel_tol=1e-12),
                 "selection score mismatch")
        chosen = prior["top"]
        need(lock["choice"] == chosen, "locked winner")
    times = check(data, chosen)
    fixed = best(times, FIXED)
    focus = chosen or data["top"]
    target = times[focus]
    oracle = list(map(min, zip(*(times[k] for k in FIXED))))
    cycles = []
    for j in range(plan["cycles"]):
        section = slice(j * len(names), (j + 1) * len(names))
        block = scores([c["rounds"][section] for c in data["cases"]], ["123", focus])
        cycles.append(comparison(block["123"], block[focus])["geomean"])
    return dict(split=data["split"], seed=data["seed"], top=data["top"], choice=chosen,
                focus=focus, best_fixed=fixed, cycle_geomeans_vs_123=cycles,
                all_geomeans_vs_123={k: comparison(times["123"], times[k])["geomean"] for k in names},
                vs_123=comparison(times["123"], target),
                vs_best_fixed=comparison(times[fixed], target),
                vs_case_fixed=comparison(oracle, target),
                by_family_vs_123={k: comparison(times["123"][3*i:3*i+3], target[3*i:3*i+3])
                                  for i, k in enumerate(groups[data["split"]])})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="omit for the eligibility screen alone")
    parser.add_argument("--metadata", type=Path, default=Path("."))
    args = parser.parse_args()
    def read(name):
        return (args.metadata / name).read_bytes()

    try:
        if args.file is None:
            doc = parse(read("eligibility.json"))
            report = dict(eligible=eligible(parse(read("plan.json")), doc),
                          failed=list(doc["failed"]), python=doc["python"])
        else:
            report = verify(args.file.read_bytes(), read)
        print(json.dumps(report, indent=2, allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError, IndexError, ArithmeticError, AttributeError) as exc:
        parser.error(str(exc))
