"""Paired comparisons of per-case timing medians. Speedups above one favor the candidate."""
from fractions import Fraction
from math import exp, fsum, isfinite, log
from random import Random
from statistics import median

_DRAWS = 2000
_SEED = 314159
_REFERENCES = ("direct", "strongest_fixed", "best_per_case")


def _prepare(samples, baselines, candidates):
    """Convert each duration to exact integer ticks in one shared binary unit."""
    if not isinstance(samples, dict) or not samples:
        raise ValueError("expected a nonempty dictionary of cases")
    if any(not isinstance(seq, (list, tuple)) for seq in (baselines, candidates)):
        raise ValueError("method names must be lists or tuples")
    names = tuple(baselines) + tuple(candidates)
    if not baselines or baselines[0] != "direct":
        raise ValueError("first baseline must be direct")
    if any(type(x) is not str or not x for x in (*samples, *names)):
        raise ValueError("case and method names must be nonempty strings")
    if len(set(names)) != len(names):
        raise ValueError("repeated method name")

    scale = 1
    data = []
    for case in sorted(samples):
        record = samples[case]
        if not isinstance(record, dict) or not all(m in record for m in names):
            raise ValueError(f"{case} is missing a requested method")
        columns = []
        for name in names:
            xs = record[name]
            if not isinstance(xs, (list, tuple)) or not xs:
                raise ValueError(f"{case}/{name} needs a nonempty sequence of rounds")
            if columns and len(xs) != len(columns[0]):
                raise ValueError(f"{case} has unpaired rounds")
            parts = []
            for x in xs:
                if type(x) not in (int, float) or x <= 0 or (type(x) is float and not isfinite(x)):
                    raise ValueError(f"{case}/{name} needs positive finite nanoseconds")
                p, q = x.as_integer_ratio()
                scale = max(scale, q)
                parts.append((p, q))
            columns.append(parts)
        data.append(columns)
    # All denominators are powers of two. Integer arithmetic preserves exact
    # ordering and threshold decisions even when two displayed ratios coincide.
    for columns in data:
        for i, column in enumerate(columns):
            columns[i] = [2 * p * (scale // q) for p, q in column]
    return names, data, 2 * scale


def _median_ticks(xs):
    # Every observation is an even number of ticks, so midpoints are exact.
    ordered = sorted(xs)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) // 2


def _ratio(base, candidate):
    try:
        result = base / candidate
    except OverflowError as exc:
        raise ValueError("speed ratio exceeds the floating-point range") from exc
    if not result or not isfinite(result):
        raise ValueError("speed ratio outside the positive floating-point range")
    return result


def _ns(ticks, unit):
    integer, remainder = divmod(ticks, unit)
    if not remainder:
        # Confirm exceptionally large integers can be encoded under the
        # interpreter's current decimal conversion limit, without changing it.
        if integer.bit_length() > 2048:
            str(integer)
        return integer
    try:
        return ticks / unit
    except OverflowError as exc:
        raise ValueError("fractional nanosecond total exceeds the floating-point range") from exc


def _bounds(values):
    """Central 95% interval using one-based nearest ranks."""
    x = sorted(values)
    return [x[(len(x) - 1) // 40], x[(39 * len(x) - 1) // 40]]


def _geomean(ratios):
    low, high = min(ratios), max(ratios)
    if low == high:
        return low
    mean_log = fsum(map(log, ratios)) / len(ratios)
    # Rounding logs near a floating-point endpoint can leave the input range.
    if mean_log >= log(high):
        return high
    return max(low, min(high, exp(mean_log)))


def _median_ratio(base, candidate, ratios):
    """Avoid a second rounding when averaging two central ratios."""
    n = len(ratios)
    mid = n // 2
    if n % 2:
        return sorted(ratios)[mid]
    order = sorted(range(n), key=ratios.__getitem__)
    i, j = order[mid - 1], order[mid]
    if ratios[i] == ratios[j]:
        return ratios[i]
    # Ties on either side of the gap can hide different exact fractions.
    if mid > 1 and (ratios[order[mid - 2]] == ratios[i] or ratios[order[mid + 1]] == ratios[j]):
        return float(median(Fraction(b, c) for b, c in zip(base, candidate)))
    return ((base[i] * candidate[j] + base[j] * candidate[i])
            / (2 * candidate[i] * candidate[j]))


def _point(cases, base, candidate):
    exact = [Fraction(b, c) for b, c in zip(base, candidate)]
    worst = min(range(len(cases)), key=exact.__getitem__)
    wins = sum(x > 1 for x in exact)
    losses = [name for name, x in zip(cases, exact) if x < 1]
    middle = median(exact)
    return {
        "median_ratio": float(middle),
        "geomean_ratio": _geomean(list(map(float, exact))),
        "sum_ratio": sum(base) / sum(candidate),
        "worst_case": cases[worst],
        "worst_ratio": float(exact[worst]),
        "wins": wins, "ties": len(cases) - wins - len(losses), "losses": len(losses),
        "wins_gt_10pct": sum(10 * b > 11 * c for b, c in zip(base, candidate)),
        "losses_gt_10pct": sum(10 * c > 11 * b for b, c in zip(base, candidate)),
        "loss_cases": losses,
    }


def _references(rows, k):
    """Columns are methods. Choose one global baseline and a separate oracle."""
    columns = tuple(zip(*rows))
    totals = tuple(map(sum, columns))
    winner = min(range(k), key=totals.__getitem__)
    oracle = tuple(min(row[:k]) for row in rows)
    return columns, totals, winner, (columns[0], columns[winner], oracle)


def _paired(columns, rng):
    n = len(columns[0])
    indices = [rng.randrange(n) for _ in range(n)]
    return tuple(_median_ticks([xs[i] for i in indices]) for xs in columns)


def _bootstrap(data, k, cases, names, unit, report):
    """Keep cases fixed. Resample round indices jointly within each case."""
    rng = Random(_SEED)
    winners = []
    history = [[] for _ in cases]
    sums = {m: [] for m in names}
    oracle_totals = []
    intervals = {(m, ref): ([], [], []) for m in names[k:] for ref in _REFERENCES}

    for _ in range(_DRAWS):
        rows = [_paired(columns, rng) for columns in data]
        for series, row in zip(history, rows):
            series.append(row)
        columns, totals, winner, refs = _references(rows, k)
        winners.append(winner)
        for name, total in zip(names, totals):
            sums[name].append(total)
        oracle_totals.append(sum(refs[2]))
        reference_totals = (totals[0], totals[winner], oracle_totals[-1])
        for ref, base, total in zip(_REFERENCES, refs, reference_totals):
            for j in range(k, len(names)):
                ratios = [_ratio(b, c) for b, c in zip(base, columns[j])]
                med, geo, overall = intervals[names[j], ref]
                geo.append(_geomean(ratios))
                overall.append(total / totals[j])
                med.append(_median_ratio(base, columns[j], ratios))

    report["sum_of_medians_ns_ci95"] = {
        m: [_ns(x, unit) for x in _bounds(values)] for m, values in sums.items()
    }
    report["best_per_case_sum_ns_ci95"] = [_ns(x, unit) for x in _bounds(oracle_totals)]
    for (m, ref), (med, geo, overall) in intervals.items():
        report["candidates"][m][ref]["ci95"] = {
            "median_ratio": _bounds(med), "geomean_ratio": _bounds(geo),
            "sum_ratio": _bounds(overall),
        }
    for case, rows in zip(cases, history):
        rec = report["cases"][case]
        columns = tuple(zip(*rows))
        rec["median_ns_ci95"] = {
            m: [_ns(x, unit) for x in _bounds(col)] for m, col in zip(names, columns)
        }
        refs = (columns[0], [row[w] for row, w in zip(rows, winners)],
                [min(row[:k]) for row in rows])
        rec["ratio_ci95"] = {
            names[j]: {ref: _bounds(b / c for b, c in zip(base, columns[j]))
                       for ref, base in zip(_REFERENCES, refs)}
            for j in range(k, len(names))
        }
    return {names[j]: winners.count(j) for j in range(k)}


def summarize(samples, baselines, candidates):
    """Return a JSON-ready report for samples[case][method] in paired round order.

    Each list holds positive nanosecond timings. The first baseline is direct.
    The strongest fixed baseline minimizes the sum of case medians. The separate
    best_per_case reference may use a different baseline on each case.
    """
    names, data, unit = _prepare(samples, baselines, candidates)
    cases, k = sorted(samples), len(baselines)
    rows = [tuple(map(_median_ticks, cols)) for cols in data]
    columns, totals, winner, refs = _references(rows, k)
    report = {
        "case_count": len(cases), "baselines": list(names[:k]),
        "strongest_fixed": names[winner],
        "strongest_fixed_ties": [m for m, t in zip(names[:k], totals) if t == totals[winner]],
        "sum_of_medians_ns": {m: _ns(t, unit) for m, t in zip(names, totals)},
        "best_per_case_sum_ns": _ns(sum(refs[2]), unit),
        "cases": {}, "candidates": {},
    }
    for i, (case, row) in enumerate(zip(cases, rows)):
        ties = [m for m, t in zip(names[:k], row) if t == refs[2][i]]
        report["cases"][case] = {
            "rounds": len(data[i][0]),
            "median_ns": {m: _ns(t, unit) for m, t in zip(names, row)},
            "best_baseline": ties[0], "best_baseline_ties": ties,
            "ratios": {
                names[j]: {ref: _ratio(base[i], row[j]) for ref, base in zip(_REFERENCES, refs)}
                for j in range(k, len(names))
            },
        }
    for j in range(k, len(names)):
        report["candidates"][names[j]] = {
            ref: _point(cases, base, columns[j]) for ref, base in zip(_REFERENCES, refs)
        }
    picks = _bootstrap(data, k, cases, names, unit, report)
    report["bootstrap"] = {
        "draws": _DRAWS, "seed": _SEED, "level": 0.95,
        "strongest_fixed_picks": picks,
    }
    return report
