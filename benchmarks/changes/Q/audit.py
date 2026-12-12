"""Independent validation and scoring of decoded incremental timing records."""
from collections import Counter
from fractions import Fraction
from math import ldexp, prod
from re import fullmatch
from sys import float_info


_CONTROLS = ("direct", "flush", "validate", "indexed")
_OPTIONAL = ("A", "B", "E", "trie")
_SEEDS = (399989, 771217)
_PREFIXES = {"streams": "ffgghhjjoopp", "source": "nn"}
_FIELDS = "stage python machine os seed hash_seed methods cases sources".split()


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _object(value, fields, where):
    _require(type(value) is dict and all(type(k) is str for k in value),
             f"{where} must be a JSON object")
    if fields is not None:
        _require(value.keys() == set(fields), f"{where} has missing or unexpected fields")


def _count(value, where, minimum=0):
    _require(type(value) is int and value >= minimum, f"{where} must be an integer >= {minimum}")
    return value


def _work(case, methods, where):
    outputs = _count(case["outputs"], f"{where}.outputs")
    work = case["work"]
    _object(work, methods, f"{where}.work")
    calls = {}
    for method, counts in work.items():
        path = f"{where}.work.{method}"
        _require(type(counts) is list and len(counts) == 2, f"{path} must be [calls, reads]")
        calls[method] = _count(counts[0], f"{path} calls")
        reads = _count(counts[1], f"{path} reads")
        _require(calls[method] or not reads, f"{path} has reads without calls")
        _require(outputs or not calls[method], f"{path} has calls without requests")
        _require(not outputs or calls[method], f"{path} has requests without a first call")
    _require(calls["direct"] == outputs, f"{where} direct calls must equal outputs")
    for method in _CONTROLS[1:]:
        _require(calls[method] <= outputs, f"{where} {method} calls exceed outputs")
    if "trie" in calls:
        _require(calls["trie"] == min(calls.values()), f"{where} trie calls exceed another method")

    # Every distinct request and read trace must have been evaluated at
    # least once. A black box could otherwise differ on that trace alone.
    # The maximum reads in a single call cannot exceed any method's total.
    fewest_reads = min(r for c, r in work.values())
    _require(all(r <= c * fewest_reads for c, r in work.values()),
             f"{where} has incompatible read totals")
    if min(calls.values()) == 1:
        # One call can cover only one trace. All invocations repeat it.
        per_call = next(r for c, r in work.values() if c == 1)
        _require(all(r == c * per_call for c, r in work.values()),
                 f"{where} has inconsistent reads for a single trace")


def _timings(rounds, methods, where):
    """Validate both balances independently and return twice each median."""
    m = len(methods)
    _require(type(rounds) is list and len(rounds) == 2 * m,
             f"{where} requires exactly {2*m} timed rounds")
    slots, neighbors = Counter(), Counter()
    samples = {method: [] for method in methods}
    for i, row in enumerate(rounds):
        path = f"{where}.rounds[{i}]"
        _object(row, ("order", "ns"), path)
        order, ns = row["order"], row["ns"]
        _require(type(order) is list and len(order) == m and all(type(k) is str for k in order)
                 and set(order) == set(methods), f"{path}.order must be a permutation")
        _object(ns, methods, f"{path}.ns")
        slots.update(enumerate(order))
        neighbors.update(zip(order, order[1:]))
        for k in methods:
            samples[k].append(_count(ns[k], f"{path}.ns.{k}", 1))
    _require(all(slots[i, k] == 2 for i in range(m) for k in methods),
             f"{where} has unbalanced positions")
    _require(all(neighbors[a, b] == 2 for a in methods for b in methods if a != b),
             f"{where} has unbalanced directed neighbors")
    return {k: sum(sorted(values)[m - 1:m + 1]) for k, values in samples.items()}


def _read(record):
    _object(record, _FIELDS, "record")
    stage = record["stage"]
    _require(type(stage) is str and stage in _PREFIXES, "invalid stage")
    for key in ("python", "machine", "os"):
        _require(type(record[key]) is str and record[key].strip(), f"invalid {key}")
    _require(fullmatch(r"3\.[1-9][0-9]+\.[0-9]+(?:(?:a|b|rc)[0-9]+)?\+?", record["python"]),
             "expected a Python 3.10+ version")
    _require(type(record["seed"]) is int and record["seed"] in _SEEDS, "invalid seed")
    _require(type(record["hash_seed"]) is str and record["hash_seed"] == "280173",
             "invalid hash_seed")
    _object(record["sources"], None, "sources")

    methods = record["methods"]
    _require(type(methods) is list and all(type(k) is str for k in methods),
             "methods must be a list of names")
    extra = methods[len(_CONTROLS):]
    _require(tuple(methods[:len(_CONTROLS)]) == _CONTROLS and extra
             and extra == [k for k in _OPTIONAL if k in extra], "invalid method list or order")
    cases, prefixes = record["cases"], _PREFIXES[stage]
    _require(type(cases) is list and len(cases) == len(prefixes), f"invalid {stage} case count")
    names, columns = [], {k: [] for k in methods}
    for i, (case, prefix) in enumerate(zip(cases, prefixes)):
        path = f"cases[{i}]"
        _object(case, ("name", "frames", "outputs", "work", "rounds"), path)
        name = case["name"]
        _require(type(name) is str and name.startswith(prefix + "-") and name[2:].strip(),
                 f"{path} requires a {prefix}- name")
        _require(name not in names, f"duplicate case name {name}")
        names.append(name)
        _count(case["frames"], f"{path}.frames", 1)
        _work(case, methods, name)
        for k, median2 in _timings(case["rounds"], methods, name).items():
            columns[k].append(median2)
    return names, columns


def _root(a, b, n):
    """Round the positive nth root of a/b once, using integer comparisons."""
    if a == b:
        return 1.0
    # First find floor(log2(a/b)), then the spacing of adjacent floats
    # around the root. Below the smallest normal, the spacing is constant.
    exponent = a.bit_length() - b.bit_length()
    if (a << max(0, -exponent)) < (b << max(0, exponent)):
        exponent -= 1
    unit = max(1 + exponent // n, float_info.min_exp) - float_info.mant_dig
    _require(unit <= float_info.max_exp - float_info.mant_dig, "mean exceeds float range")
    a <<= max(0, -unit * n)
    b <<= max(0, unit * n)
    # Find the largest integer mantissa whose nth power fits.
    quotient = a // b
    low, high = 0, 1 << float_info.mant_dig
    while high - low > 1:
        mid = (low + high) // 2
        if mid ** n <= quotient:
            low = mid
        else:
            high = mid
    # Compare with (low + 1/2)**n exactly. Round midpoint ties to even.
    side = (a << n) - b * (2 * low + 1) ** n
    if side > 0 or (side == 0 and low % 2):
        low += 1
    _require(low > 0, "mean below float range")
    return ldexp(low, unit)


def _scores(columns):
    """Each column holds integer doubled medians, one per case and seed."""
    direct = columns["direct"]
    numerator = prod(direct)
    result = {}
    for k, times in columns.items():
        pairs = list(zip(direct, times))
        total2 = sum(times)
        try:
            mean = _root(numerator, prod(times), len(times))
            worst = float(min(Fraction(d, t) for d, t in pairs))
            total = total2 // 2 if total2 % 2 == 0 else total2 / 2
        except OverflowError as exc:
            raise ValueError(f"{k} summary exceeds float range") from exc
        _require(worst > 0, f"{k} worst ratio below float range")
        result[k] = {
            "geomean": mean,
            "wins": sum(d > t for d, t in pairs),
            "wins_gt10": sum(10 * d > 11 * t for d, t in pairs),
            "worst": worst,
            "total_ns": total,
            "observations": len(times),
            "wins_gt10x": sum(d > 10 * t for d, t in pairs),
            "total_ns_x2": total2,
        }
    return result


def verify(record):
    """Validate one decoded record and return per-method scores against direct."""
    _, columns = _read(record)
    return _scores(columns)


def _joint(records, stage_count):
    try:
        iterator = iter(records)
    except TypeError:
        raise ValueError("records must be iterable") from None
    groups = {}
    common = None
    for record in iterator:
        names, columns = _read(record)
        signature = (record["python"], record["machine"], record["os"], tuple(columns))
        if common is None:
            common = signature
        _require(common == signature, "environment or methods differ across records")
        stage, seed = record["stage"], record["seed"]
        group = groups.setdefault(stage, {})
        _require(seed not in group, f"duplicate {stage} seed")
        group[seed] = names, columns
    _require(len(groups) == stage_count, f"expected {stage_count} distinct stage(s)")
    results = {}
    for stage, group in groups.items():
        _require(group.keys() == set(_SEEDS), f"{stage} requires both seeds")
        (left, a), (right, b) = (group[seed] for seed in _SEEDS)
        _require(left == right, f"{stage} case names or order differ between seeds")
        results[stage] = _scores({k: a[k] + b[k] for k in a})
    return results


def pooled(records):
    """Combine both seeds of one stage with equal weight per case and seed."""
    return next(iter(_joint(records, 1).values()))


def by_stage(records):
    """Cross-check the complete four-record study and keep its stages separate."""
    return _joint(records, 2)
