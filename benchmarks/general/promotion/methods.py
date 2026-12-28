"""Six first-match strategies. All scratch is local to one snapshot."""

import hashlib
from pathlib import Path
from types import ModuleType

from workloads import identity


METHODS = ("direct", "answers", "eager", "once", "delay", "ce")
CE_SHA256 = "60acd43aa7277f30ddb5bded08978672239edac1bb2ea4585897dd144788d36e"
DEFAULT = Path(__file__).resolve().parents[1] / "ideas" / "CE" / "experiment.py"


def load_subject(path=DEFAULT):
    source = Path(path).read_bytes()
    if hashlib.sha256(source).hexdigest() != CE_SHA256:
        raise ValueError("Expected the frozen CE source")
    module = ModuleType("_frozen_ce")
    exec(compile(source, "ideas/CE/experiment.py", "exec"), module.__dict__)
    return module


def _scan(rows, key, wanted, start=0):
    if key is identity:
        try:
            return rows.index(wanted, start)
        except ValueError:
            return -1
    if start:
        for i in range(start, len(rows)):
            if key(rows[i]) == wanted:
                return i
    else:
        for i, row in enumerate(rows):
            if key(row) == wanted:
                return i
    return -1


def _direct(rows, key, wants):
    if key is identity:
        index = rows.index
        out = []
        for wanted in wants:
            try:
                out.append(index(wanted))
            except ValueError:
                out.append(-1)
        return tuple(out)
    return tuple(_scan(rows, key, wanted) for wanted in wants)


def solve(method, ce, key, rows, wants, k):
    if method == "direct":
        return _direct(rows, key, wants)
    if method == "answers":
        table = {}
        out = []
        for wanted in wants:
            result = table.get(wanted)
            if result is None:
                result = _scan(rows, key, wanted)
                if len(table) < k:
                    table[wanted] = result
            out.append(result)
        return tuple(out)
    if method == "eager":
        # Overwrite in reverse order so the earliest duplicate wins.
        if key is identity:
            table = {rows[i]: i for i in range(k - 1, -1, -1)}
        else:
            table = {key(rows[i]): i for i in range(k - 1, -1, -1)}
        if k == len(rows):
            return tuple(table.get(w, -1) for w in wants)
        out = []
        for wanted in wants:
            result = table.get(wanted)
            if result is None:
                result = _scan(rows, key, wanted, k)
            out.append(result)
        return tuple(out)

    engine = ce.TwoTouch(rows, key, k)
    index = engine.find
    if method == "ce":
        return tuple(map(index, wants))
    if method == "once":
        engine.seen = k
        return tuple(map(index, wants))
    if method == "delay":
        it = iter(wants)
        out = []
        if wants:
            out.append(index(next(it)))
        engine.seen = k
        out.extend(map(index, it))
        return tuple(out)
    raise ValueError(method)


def run(method, ce, key, samples):
    return tuple(solve(method, ce, key, *table) for table in samples)


def oracle(key, samples):
    """Independent projected tuple search. No result table or prefix."""
    all_answers = []
    for rows, wants, _ in samples:
        keys = tuple(map(key, rows))
        answers = []
        for wanted in wants:
            try:
                result = keys.index(wanted)
            except ValueError:
                result = -1
            answers.append(result)
        all_answers.append(tuple(answers))
    return tuple(all_answers)


def require(actual, expected):
    if (type(actual) is not tuple or
            any(type(group) is not tuple or any(type(i) is not int for i in group)
                for group in actual) or actual != expected):
        raise ValueError("Wrong output, order or type")


def _counts(method, keys, wants, k, answers):
    """Logical visits, table writes, probes, maximum resident entries."""
    n = len(keys)
    depths = [n if x == -1 else x + 1 for x in answers]
    if method == "direct":
        return sum(depths), 0, 0, 0
    if method == "answers":
        cached = set()
        visits = 0
        for w, d in zip(wants, depths):
            if w not in cached:
                visits += d
                if len(cached) < k:
                    cached.add(w)
        return visits, len(cached), len(wants), len(cached)
    if method == "eager":
        tail = sum(max(d - k, 0) for d in depths)
        return k + tail, k, len(wants), len(set(keys[:k]))
    if not k:
        return sum(depths), 0, 0, 0

    initial = 0
    if method == "delay" and depths:
        initial = depths.pop(0)
    a, b = sorted([min(d, k) for d in depths] + [0, 0], reverse=True)[:2]
    visits = initial + a + sum(max(d - k, 0) for d in depths)
    if method == "ce":
        return visits + b, b, max(len(depths) - 2, 0), len(set(keys[:b]))
    return visits, a, max(len(depths) - 1, 0), len(set(keys[:a]))


def _check_meter(ce, method, key, rows, wants, k, answers, costs):
    meter = ce._Meter(key)
    engine = ce.TwoTouch(rows, meter.key, k)
    engine.table = meter
    out = []
    for i, w in enumerate(wants):
        if (i == 0 and method == "once") or (i == 1 and method == "delay"):
            engine.seen = k
        out.append(engine.find(w))
        if len(meter) > k:
            raise ValueError("Slot cap exceeded")
    require((tuple(out),), (answers,))
    if (meter.visits, meter.updates, meter.probes, len(meter)) != costs:
        raise ValueError("Meter disagrees with structural counts")


def work(key, samples, expected, ce=None):
    totals = {m: [0, 0, 0, 0] for m in METHODS}
    for (rows, wants, k), answers in zip(samples, expected):
        keys = tuple(map(key, rows))
        for m in METHODS:
            costs = _counts(m, keys, wants, k, answers)
            if ce is not None and m in ("once", "ce", "delay"):
                _check_meter(ce, m, key, rows, wants, k, answers, costs)
            bucket = totals[m]
            for i in range(3):
                bucket[i] += costs[i]
            bucket[3] = max(bucket[3], costs[3])
    return totals
