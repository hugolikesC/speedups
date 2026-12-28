"""Assign paired exhibit benches and prepare orders for missing signs."""

from collections import Counter
from random import Random
from re import findall


_EXHIBITS = b"ABCDEFGHIJKLMNOP"
_N = len(_EXHIBITS)
_TAGS = tuple(bytes((code, kind)) for kind in b"tbs" for code in _EXHIBITS)
_PER_BENCH = 6


def label():
    return "Garden exhibit bench loans and sign printing"


def _stream(rng, turnover):
    kinds = b"t" * 768 + b"b" * 128 + b"s" * 112
    frames = []
    for step in range(20):
        if step == 0 or turnover:
            active = bytes(rng.sample(_EXHIBITS, rng.randint(12, 16)))
            assigned = rng.choices(active + b"-", k=768)
            assigned.extend(rng.choices(_EXHIBITS + b"-", k=240))
        else:
            # Retag a short run of trays, benches or existing signs.
            first, stop = rng.choice(((0, 768), (768, 896), (896, 1008)))
            length = rng.randint(1, 5)
            start = rng.randint(first, stop - length)
            assigned[start:start + length] = [rng.choice(_EXHIBITS + b"-")] * length
        frames.append(b"".join(b"%04d %c%c\n" % (i, owner, kind)
                               for i, (owner, kind) in enumerate(zip(assigned, kinds), 1)))
    return tuple(frames)


def inputs(seed):
    rng = Random(seed)
    return {"local": _stream(rng, False), "turnover": _stream(rng, True)}


def direct(payload):
    reports = []
    for data in payload:
        # Whole records alternate serial numbers and tags.
        counts = Counter(data.split()[1::2])
        totals = [counts[tag] for tag in _TAGS]
        trays, benches, signs = totals[:_N], totals[_N:2 * _N], totals[2 * _N:]
        need = [(t + _PER_BENCH - 1) // _PER_BENCH for t in trays]
        plan = []
        for i, required in enumerate(need):
            home = min(required, benches[i])
            loan = 0
            if required > home:
                other = i ^ 1
                loan = min(required - home, max(0, benches[other] - need[other]))
            used = home + loan
            waiting = max(0, trays[i] - _PER_BENCH * used)
            plan.append((home, loan, waiting, max(0, used - signs[i])))
        reports.append(tuple(plan))
    return tuple(reports)


def _scan(data):
    # Only complete tags contribute, even when a cut bisects a row.
    counts = Counter(findall(rb"[A-P][tbs]", data))
    return data[:1], data[-1:], tuple(counts[tag] for tag in _TAGS)


def _merge(left, right):
    start, last, a = left
    first, end, b = right
    joint = last + first
    totals = tuple(x + y + (tag == joint) for x, y, tag in zip(a, b, _TAGS))
    return start or first, end or last, totals


def _compute(q, read, ask):
    # Each layer has one question per exhibit, in alphabetical order.
    layer, i = divmod(q, _N)
    if layer == 0:  # Benches needed
        return (read(i) + _PER_BENCH - 1) // _PER_BENCH
    if layer == 1:  # Benches available to lend
        return max(0, read(_N + i) - ask(i))
    if layer == 2:  # Own benches occupied
        need = ask(i)
        return min(need, read(_N + i)) if need else 0
    if layer == 3:  # Only a shortfall brings the partner into the calculation.
        short = ask(i) - ask(2 * _N + i)
        return min(short, ask(_N + (i ^ 1))) if short else 0
    used = ask(2 * _N + i) + ask(3 * _N + i)
    if layer == 4:
        return max(0, read(i) - used * _PER_BENCH)
    return max(0, used - read(2 * _N + i)) if used else 0


def integrated(engine, payload):
    manifest = engine.documents(_scan, _merge)
    requests = tuple(layer * _N + i for i in range(_N) for layer in range(2, 6))
    previous = None
    reports = []
    for data in payload:
        totals = manifest.apply(data)[2]
        if previous is None:
            planner = engine.queries(totals, 6 * _N, _compute)
            edits = {}
        else:
            edits = {i: v for i, v in enumerate(totals) if previous[i] != v}
        answers = planner.apply(edits, requests)
        reports.append(tuple(answers[i:i + 4] for i in range(0, len(answers), 4)))
        previous = totals
    return tuple(reports)
