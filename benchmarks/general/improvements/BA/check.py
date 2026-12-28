"""Compare the full ordered replies of two reviewed modules and this one."""

import importlib.util
import sys
from bisect import bisect_left, bisect_right
from itertools import accumulate, chain, product

from improved import improved


def _load(name, path):
    # The inputs must be the two trusted, manually inspected Python files.
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _edges():
    for kind, blank in (("kits", ()), ("calendar", ()), ("search", b"")):
        yield kind + " no records", (kind, (), ((),), ())
        yield kind + " no rules", (kind, (), (), (blank, blank, blank))
        yield kind + " empty rules", (kind, (), ((),) * 5, (blank,) * 4)

    yield "crossing and overlapping", (
        "search", (b"aa", b"aaa", b"aa", b"", b"ab", b"\0", b"\xffa"),
        ((0,), (0, 1), (2, 2), (), (3,), (0, 3, 4), (5, 6), (0,)),
        (b"", b"a", b"", b"aab", b"b", b"aaa", b"\xff", b"a\0", b"\0\xffa", b""))
    words = (b"", b"a", b"ab", b"ba", b"\0", b"\0b", b"ab\0")
    phrases = tuple(a + b for a, b in product(words, repeat=2))
    yield "all short splits", (
        "search", phrases, tuple((i,) for i in range(len(phrases))),
        tuple(chain.from_iterable(product(words, repeat=2))))
    for size in (1, 256, 257):
        yield f"owner boundary {size}", (
            "search", (b"abc", b"b", b"cde", b"", b"ab", b"cd"),
            ((0, 1), (0, 2), (3,), (4, 5), (2,), (1, 3)),
            tuple(words[i % len(words)] for i in range(size - 1)) + (b"abcde",))
    # One shared absent lead suppresses all its tails across the batch.
    tokens = tuple(b"part-" + bytes((c,)) for c in range(65, 91))
    job = ("search", (b"gate",) + tokens, tuple((0, i) for i in range(1, 27)))
    reports = tuple((b" ".join(tokens) + bytes((i,))) * 2 for i in range(20))
    yield "absent gate", job + (reports,)
    # A single survivor permits direct testing. Two can force full columns.
    yield "rare gate", job + ((b"gate " + reports[0],) + reports[1:],)
    yield "two survivors", job + (tuple(b"gate " + r for r in reports[:2]) +
                                  reports[2:],)
    # A successful group cannot certify any other group in the fixed plan.
    leads = tuple(b"x" * i for i in range(1, 17))
    tails = tuple(b"y" * i for i in range(1, 9))
    yield "shared tails", (
        "search", leads + tails, tuple((i,) + tuple(range(16, 24)) for i in range(16)),
        tuple(b"x" * 18 + b"y" * i for i in range(20)))

    thresholds = (0, 1, 2, 127, 128, 129, 254, 255, 256, 2 ** 70)
    checks = tuple((j, t) for j in (0, 1) for t in thresholds)
    yield "each byte", (
        "kits", checks, tuple((i,) for i in range(len(checks))) + ((), (1, 1, 11)),
        tuple((i, 255 - i) for i in range(256)))
    kit_rules = ((0,), (1, 0), (1, 2, 1), (2,), (3,), (), (0,))
    requirements = ((0, 0), (1, 255), (0, 256), (1, 1 << 100))
    yield "large stocks", (
        "kits", requirements, kit_rules, ((0, 255), (256, 0), (257, 1 << 101)))
    yield "ragged stocks", (
        "kits", requirements, kit_rules, ((20, 255), (0, 5, 2), (300, 5, 0, 4)))
    yield "wide sparse use", (
        "kits", ((90, 3), (30, 1)), ((0,), (), (1, 0), (1,)),
        tuple((j,) * 100 for j in range(5)))

    windows = ((-3, 2), (2, 5), (0, 4), (2, 2), (-3, 2), (1, 5))
    rules = ((0,), (0, 1), (1, 2), (3, 4), (1,), (), (5, 5, 2), (0,))
    days = ((), (-5, 5), (-3,), (0, 0), (2,), (4,), (5,), (-1, 1, 2, 3, 4))
    yield "overlapping intervals", ("calendar", windows, rules, days)
    yield "fractional points", ("calendar", windows, rules, days + ((0, 1.5, 4),))
    scale = 10 ** 28
    yield "sparse axis", (
        "calendar", tuple((a * scale, b * scale) for a, b in windows),
        rules, tuple(tuple(t * scale for t in day) for day in days))
    yield "long schedules", (
        "calendar", windows, rules,
        tuple(tuple(range(start, start + 200)) for start in (-200, -3, 1, 6)))
    for copies in (1, 63, 64, 127, 128, 255, 256):
        # Pointwise OR may set more low bits than appear in any single count.
        dense_rules = ((0,) * copies, (1,) * copies, (0,) * (copies // 2) +
                       (1,) * (copies - copies // 2), (), (2, 1, 1, 2))
        yield f"counter depth {copies}", ("calendar", windows, dense_rules, days)


def _comparison_counts(payload):
    """Count the fixed plan's checks, and the inputs to packed operations."""
    kind, checks, rules, records = payload
    used = set(chain.from_iterable(rules))
    edges = sum(map(len, rules))
    if kind == "kits":
        return dict(incidences=edges, fixed_checks=len(used) * len(records),
                    packed_bytes=sum(map(len, records)),
                    translated_cells=len(used) * len(records))
    groups = {}
    for rule in rules:
        if rule:
            lead = checks[rule[0]]
            groups.setdefault(lead, set()).update(checks[i] for i in rule[1:]
                                                  if checks[i] != lead)
    calls = 0
    for record in records:
        for lead, rest in groups.items():
            calls += 1
            if kind == "search":
                passed = lead in record
            else:
                pos = bisect_left(record, lead[0])
                passed = pos == len(record) or record[pos] >= lead[1]
            if passed:
                calls += len(rest)

    if kind == "calendar":
        bounds = {x for i in used for x in checks[i] if checks[i][0] < checks[i][1]}
        span = max(bounds) - min(bounds)
        points = sum(map(len, records))
        dense = span <= min(4 * points, 64 * len(bounds))
        start, stop = min(bounds), max(bounds)
        indexed = sum(start <= t < stop for r in records for t in r) if dense else 0
        clipped = sum(bool(r) and (r[0] < start or r[-1] >= stop)
                      for r in records) if dense else 0
        return dict(incidences=edges, fixed_checks=calls, points=points,
                    endpoints=len(bounds), table_entries=span if dense else 0,
                    direct_points=indexed, clipping_searches=2 * clipped,
                    binary_points=0 if dense else points)

    ends = list(accumulate(map(len, records)))
    text = b"".join(records)
    distinct = set()
    computed = set()
    singles = 0
    for rule in rules:
        eligible = records
        for i in rule:
            if not eligible:
                break
            phrase = checks[i]
            if i not in computed:
                if len(eligible) == 1:
                    singles += 1
                else:
                    computed.add(i)
                    if phrase:
                        distinct.add(phrase)
            eligible = tuple(record for record in eligible if phrase in record)
    finds = 0
    for phrase in distinct:
        start = 0
        while True:
            finds += 1
            pos = text.find(phrase, start)
            if pos < 0:
                break
            start = ends[bisect_right(ends, pos)]
    return dict(incidences=edges, fixed_checks=calls, joined_bytes=len(text),
                phrases=len(distinct), find_calls=finds, row_lookups=finds - len(distinct),
                singleton_tests=singles)


def _compare(name, payload, trial, rival):
    _, _, rules, records = payload
    expected = trial.direct(payload)
    assert type(expected) is tuple and len(expected) == len(records)
    assert all(type(row) is bytes and len(row) == len(rules) for row in expected)
    for fn in (trial.strong, trial.optimized, rival.competitor, improved):
        reply = fn(payload)
        if type(reply) is not tuple or len(reply) != len(expected):
            raise AssertionError((name, fn.__name__, "outer tuple"))
        for j, (got, want) in enumerate(zip(reply, expected)):
            if type(got) is not bytes or got != want:
                raise AssertionError((name, fn.__name__, j, got, want))
    return len(expected), len(expected) * len(rules)


def main(trial_file, rival_file):
    trial = _load("original", trial_file)
    rival = _load("rival", rival_file)
    jobs = rows = cells = 0
    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            r, c = _compare(name, payload, trial, rival)
            jobs += 1
            rows += r
            cells += c
            print("seed", seed, name, _comparison_counts(payload))
    for name, payload in _edges():
        r, c = _compare(name, payload, trial, rival)
        jobs += 1
        rows += r
        cells += c
        if name in ("absent gate", "rare gate", "two survivors", "shared tails"):
            print(name, _comparison_counts(payload))
    print("passed", jobs, "jobs", rows, "rows", cells, "answer bytes per implementation")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("expected original trial.py and challenge competitor.py")
    main(*sys.argv[1:])
