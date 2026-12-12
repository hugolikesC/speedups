"""Audit saved race timings without running or importing the measured programs."""
from argparse import ArgumentParser
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import json
from math import exp, fsum, log
from pathlib import Path
from random import Random
from statistics import median
import sys

POLICIES = {"equal": 1, "favor_first": 9, "timed": 1, "timed_first": 9}
BASES = ("direct", "first", "second", "best_isolated", "best_control")
KNOWN = ("route-distribute", "route-collect", "route-balanced", "ids-snapshots",
         "ids-manifest", "log-early", "log-late", "log-none")
DRAWS = 2000
BOOT_SEED = 47291


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate key {key!r}")
        result[key] = value
    return result


def bad_number(token):
    raise ValueError(f"nonfinite number {token}")


def decimal_time(token):
    # Only median timings can be fractional in the saved format.
    try:
        value = Decimal(token)
    except InvalidOperation as exc:
        raise ValueError("invalid decimal timing") from exc
    require(1 <= value < 2**64, "fractional timing outside duration range")
    return value


def decode(text):
    return json.loads(text, object_pairs_hook=unique,
                      parse_float=decimal_time, parse_constant=bad_number)


def load(path):
    return decode(Path(path).read_text(encoding="utf-8"))


def fields(obj, names, where):
    require(type(obj) is dict and obj.keys() == set(names), f"{where} fields")


def integer(x, minimum=0):
    return type(x) is int and x >= minimum


def orders(methods, cycles, rng):
    """Reconstruct only the recorded rotations. Warmups consume no extra draws."""
    n = len(methods)
    for _ in range(cycles):
        permutation = list(methods)
        shifts = list(range(n))
        for seq in (permutation, shifts):
            for i in range(n - 1, 0, -1):
                j = rng.randrange(i + 1)
                seq[i], seq[j] = seq[j], seq[i]
        for shift in shifts:
            yield permutation[shift:] + permutation[:shift]


def feasible_start(n, c, m, lo, hi):
    """Can the winning method start its last turn with charge in [lo, hi]?"""
    # Its last turn is the maximum, or an earlier turn attained that maximum.
    if lo <= c - m <= hi:
        return True
    return n >= 2 and max(lo, c - m, m + n - 2) <= min(hi, c - 1, (n - 1) * m)


def race_record(work, policy, names, isolated):
    timed = policy in ("timed", "timed_first")
    weight = POLICIES[policy]
    required = {"winner", "steps"}
    if timed:
        required.update(("charged_ns", "largest_ns"))
    fields(work, required, policy)
    for key in required - {"winner"}:
        fields(work[key], names, key)
        require(all(integer(x) for x in work[key].values()), f"invalid {key}")
    first, second = names
    a, b = isolated[first], isolated[second]
    p, q = (work["steps"][m] for m in names)
    winner = work["winner"]
    require(winner in names, "unknown winner")
    require(p >= 1 and ((winner == first and p == a and q < b)
                        or (winner == second and q == b and p < a)), "winner or step counts")
    if not timed:
        # Each complete block has weight first advances, then one second.
        if a <= weight * b:
            expected = first, a, (a - 1) // weight
        else:
            expected = second, weight * b, b
        require((winner, p, q) == expected, "fixed-step winner or side counts")
        return

    x, y = (work["charged_ns"][m] for m in names)
    u, v = (work["largest_ns"][m] for m in names)
    for n, c, m in ((p, x, u), (q, y, v)):
        require(0 <= m <= c and n <= c <= m * n, "charge outside per-step bounds")
        # At least one turn reaches the maximum. All others cost at least one.
        if n:
            require(c >= m + n - 1, "no turn can attain the reported maximum")
    require(x <= weight * y + u and weight * y <= x + weight * v, "weighted charge bound")
    # Merge increasing start priorities. The first method goes first on ties.
    # Putting the losing method's largest turn last minimizes its final start.
    if winner == first:
        ok = feasible_start(p, x, u, weight * (y - v) + 1 if q else 0, weight * y)
    else:
        ok = feasible_start(q, y, v, (x - u + weight - 1) // weight, (x - 1) // weight)
    require(ok, "no charge history permits the reported finish")


def middle_pair(xs):
    """Twice the median, in integer nanoseconds."""
    x = sorted(xs)
    return x[(len(x) - 1) // 2] + x[len(x) // 2]


def nanoseconds(twice):
    return twice // 2 if twice % 2 == 0 else twice / 2


def checked_case(record, rng, cycles):
    fields(record, ("case", "methods", "isolated", "median_ns", "rounds"), "case")
    names = record["methods"]
    require(type(names) is list and len(names) == 2 and all(type(m) is str and m for m in names),
            "expected two method names")
    methods = ["direct", *names, *POLICIES]
    require(len(set(methods)) == 7, "duplicate or reserved method")
    isolated = record["isolated"]
    fields(isolated, names, "isolated")
    require(all(integer(x, 1) for x in isolated.values()), "invalid isolated work")
    fields(record["median_ns"], methods, "median_ns")
    rounds = record["rounds"]
    require(type(rounds) is list and len(rounds) == 7 * cycles, "wrong round count")
    counts = {k: [0] * 7 for k in methods}
    times = {k: [] for k in methods}
    wins = {k: dict.fromkeys(names, 0) for k in POLICIES}
    for i, (raw, expected) in enumerate(zip(rounds, orders(methods, cycles, rng)), 1):
        fields(raw, ("order", "row"), f"round {i}")
        require(raw["order"] == expected, f"round {i} order differs from seed")
        fields(raw["row"], methods, f"round {i} row")
        for j, method in enumerate(raw["order"]):
            counts[method][j] += 1
            pair = raw["row"][method]
            where = f"round {i} {method}"
            require(type(pair) is list and len(pair) == 2 and integer(pair[0], 1)
                    and pair[0].bit_length() <= 64, f"{where} duration or record")
            ns, work = pair
            times[method].append(ns)
            if method == "direct":
                require(work is None, f"{where} unexpected work")
            elif method in isolated:
                require(integer(work, 1) and work == isolated[method], f"{where} isolated steps")
            else:
                try:
                    race_record(work, method, names, isolated)
                except ValueError as exc:
                    raise ValueError(f"{where} {exc}") from exc
                wins[method][work["winner"]] += 1
    require(all(row == [cycles] * 7 for row in counts.values()), "unbalanced positions")
    med = {}
    for method in methods:
        med[method] = middle_pair(times[method])
        value = record["median_ns"][method]
        require(type(value) in (int, float, Decimal) and value == Fraction(med[method], 2),
                f"{method} incorrect median")
    return med, wins, (times["direct"], times["timed"])


def work_totals(records):
    """Sum actual advances and charges across every recorded round by role."""
    totals = {}
    for policy in ("isolated", *POLICIES):
        steps = [0, 0]
        wins = [0, 0]
        charged = [0, 0]
        for case in records:
            methods = case["methods"]
            for row in case["rounds"]:
                for i, side in enumerate(methods):
                    if policy == "isolated":
                        steps[i] += row["row"][side][1]
                    else:
                        work = row["row"][policy][1]
                        steps[i] += work["steps"][side]
                        wins[i] += work["winner"] == side
                        if "charged_ns" in work:
                            charged[i] += work["charged_ns"][side]
        totals[policy] = {"steps": steps}
        if policy != "isolated":
            totals[policy]["wins"] = wins
        if any(charged):
            totals[policy]["charged_ns"] = charged
    return totals


def comparison(baseline, candidate, labels):
    ratios = [Fraction(x, y) for x, y in zip(baseline, candidate)]
    worst = min(range(len(labels)), key=ratios.__getitem__)
    return {
        "median_ratio": float(median(ratios)),
        "geomean_ratio": exp(fsum(map(log, ratios)) / len(ratios)),
        "sum_ratio": sum(baseline) / sum(candidate),
        "wins": sum(r > 1 for r in ratios), "ties": ratios.count(1),
        "losses": sum(r < 1 for r in ratios),
        "worst_case": labels[worst], "worst_ratio": float(ratios[worst]),
    }


def bounds(values):
    values.sort()
    return [values[(DRAWS - 1) // 40], values[(39 * DRAWS - 1) // 40]]


def uncertainty(series, cases):
    """Resample paired direct and timed observations, holding the workload fixed."""
    rng = Random(BOOT_SEED)
    paired = [[] for _ in series]

    def round_draw():
        result = []
        for (d, t), saved in zip(series, paired):
            n = len(d)
            ix = [rng.randrange(n) for _ in range(n)]
            a = middle_pair(d[i] for i in ix)
            b = middle_pair(t[i] for i in ix)
            saved.append(a / b)
            result.append((a, b))
        return result

    def summarize(draw):
        draws = {key: [] for key in ("median_ratio", "geomean_ratio", "sum_ratio")}
        for _ in range(DRAWS):
            direct, timed = zip(*draw())
            ratios = [a / b for a, b in zip(direct, timed)]
            # Round the midpoint of two ratios only after taking their mean.
            center = (median(ratios) if len(ratios) % 2 else
                      float(median(Fraction(a, b) for a, b in zip(direct, timed))))
            draws["median_ratio"].append(center)
            draws["geomean_ratio"].append(exp(fsum(map(log, ratios)) / len(ratios)))
            draws["sum_ratio"].append(sum(direct) / sum(timed))
        return {k: bounds(v) for k, v in draws.items()}

    bands = summarize(round_draw)
    for rec, values in zip(cases, paired):
        rec["direct_over_timed_ci95"] = bounds(values)

    # Redrawing both complete rotations preserves position balance. The four
    # ordered choices are AA, AB, BA, BB. AB and BA have identical medians.
    pools = []
    for d, t in series:
        a = middle_pair(d[:7]), middle_pair(t[:7])
        b = middle_pair(d[7:]), middle_pair(t[7:])
        both = middle_pair(d), middle_pair(t)
        pools.append((a, both, both, b))
    cycles = summarize(lambda: [rng.choice(pool) for pool in pools])
    return {"seed": BOOT_SEED, "draws": DRAWS, "direct_over_timed_ci95": bands,
            "balanced_cycle_sensitivity": cycles}


def audit(report, plan=None):
    """Return verified comparisons or raise ValueError describing the first failure."""
    if plan is None:
        plan = load(Path(__file__).with_name("plan.json"))
    keys = {"python", "os", "machine", "scheduler", "seed", "cycles", "known", "cases"}
    if type(report) is dict and "runner" in report:
        keys.add("runner")
    fields(report, keys, "report")
    require(all(type(report[k]) is str for k in ("python", "os", "machine")), "metadata")
    require(type(report["known"]) is bool, "invalid known flag")
    require(report["scheduler"] == plan["scheduler"], "scheduler digest")
    if "runner" in report:
        require(report["runner"] == plan["runner"], "runner digest")
    seed, cycles = report["seed"], report["cycles"]
    require(integer(seed) and seed in plan["seeds"], "unplanned seed")
    require(integer(cycles) and cycles == plan["cycles"] == 2, "unplanned cycle count")
    raw = report["cases"]
    groups = plan["groups"]
    expected = len(KNOWN) if report["known"] else 3 * len(groups)
    require(type(raw) is list and len(raw) == expected, "wrong number of cases")
    rng = Random(seed)
    cases, labels, series = [], [], []
    columns = {key: [] for key in (*BASES, *POLICIES)}
    for i, record in enumerate(raw):
        label = record.get("case") if type(record) is dict else None
        require(type(label) is str and label not in labels, "missing or duplicate case")
        if report["known"]:
            require(label == KNOWN[i], f"unexpected development case {label}")
        else:
            require(label.startswith(groups[i // 3].lower() + "-"), f"wrong case group {label}")
        try:
            med, wins, paired = checked_case(record, rng, cycles)
        except ValueError as exc:
            raise ValueError(f"{label} {exc}") from exc
        first, second = record["methods"]
        best_iso = min((first, second), key=med.__getitem__)
        best = min(("direct", best_iso), key=med.__getitem__)
        roles = dict(zip(BASES, ("direct", first, second, best_iso, best)))
        for role in columns:
            columns[role].append(med[roles.get(role, role)])
        ratios = {p: {r: med[m] / med[p] for r, m in roles.items()} for p in POLICIES}
        cases.append({"case": label, "methods": [first, second], "isolated": record["isolated"].copy(),
                      "median_ns": {m: nanoseconds(t) for m, t in med.items()}, "best_control": best,
                      "best_isolated": best_iso, "race_wins": wins, "ratios": ratios})
        labels.append(label)
        series.append(paired)
    totals = {m: sum(col) for m, col in columns.items()}
    n = len(cases) * 7 * cycles
    return {
        "known": report["known"], "seed": seed, "runner": report.get("runner"),
        "scheduler": report["scheduler"], "case_count": len(cases), "rounds": n,
        "rounds_per_case": 7 * cycles, "visits_per_position": cycles,
        "checks": {"medians": 7 * len(cases), "elapsed_samples": 7 * n,
                   "isolated_step_records": 2 * n, "fixed_schedules": 2 * n,
                   "timed_schedules": 2 * n, "timed_side_bounds": 4 * n, "charge_bounds": 4 * n},
        "work_totals": work_totals(raw),
        "sum_of_medians_ns": {m: nanoseconds(t) for m, t in totals.items()},
        "direct_over_total": {m: totals["direct"] / t for m, t in totals.items()},
        "policies": {p: {r: comparison(columns[r], columns[p], labels) for r in BASES}
                     for p in POLICIES},
        "uncertainty": uncertainty(series, cases), "cases": cases,
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        out = audit(load(args.file))
        print(json.dumps(out, allow_nan=False, separators=(",", ":")))
    except (OSError, ValueError, OverflowError, RecursionError, KeyError) as exc:
        print(f"audit failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
