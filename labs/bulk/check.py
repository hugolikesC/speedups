"""Independent literal checks for aggregate scores, selection and file input."""
from __future__ import annotations

import argparse
from itertools import product
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from types import MappingProxyType

if __package__:
    from . import bench, bench_facets, score
    from .facets import Facets
    from .cohorts import Ballot, Bulk, Numbers, Vote, positions, _transpose
else:
    import bench
    import bench_facets
    from facets import Facets
    import score
    from cohorts import Ballot, Bulk, Numbers, Vote, positions, _transpose

HERE = Path(__file__).resolve().parent


def check(test, message):
    if not test:
        raise AssertionError(message)


def literal(flags, k):
    good = sum(x is True for x in flags)
    bad = sum(x is False for x in flags)
    if good >= k:
        return True
    if len(flags) - bad < k:
        return False
    return None


def masks(vote, expected):
    """Decode with byte-sized accesses rather than any query implementation."""
    for actual, outcome in ((vote.yes, True), (vote.no, False), (vote.unknown, None)):
        check([i for i, x in enumerate(expected) if x is outcome] == list(positions(actual)),
              ("wrong outcome", outcome, expected[:8]))


def flags():
    total = 0
    for width in range(1, 8):
        fields = tuple(map(str, range(width)))
        cases = list(product([False, True, None], repeat=width))
        idx = Bulk.from_rows((dict(zip(fields, xs)) for xs in cases), metrics=fields)
        columns = [idx.metric(f) for f in fields]
        ballot = Ballot(columns)
        for k in range(-1, width + 2):
            expected = [literal(xs, k) for xs in cases]
            masks(ballot.at_least(k), expected)
            total += len(cases)
            if 1 <= k <= width:
                masks(bench.dp_threshold(columns, k), expected)
        a, b = columns[0], columns[-1]
        masks(~a, [None if xs[0] is None else not xs[0] for xs in cases])
        masks(a & b, [literal([xs[0], xs[-1]], 2) for xs in cases])
        masks(a | b, [literal([xs[0], xs[-1]], 1) for xs in cases])
    return total


def numbers():
    rng = Random(831)
    tested = 0
    for n in (0, 1, 2, 7, 8, 9, 15, 16, 17, 31, 32, 63, 64, 65, 255, 256, 257, 1031):
        data = bytes(rng.randrange(256) for _ in range(n))
        for bit, plane in enumerate(_transpose(data)):
            check(list(positions(plane)) == [i for i, v in enumerate(data) if v & (1 << bit)],
                  "transpose crossed a record boundary")
        for width in (1, 8, 9, 16, 17, 24, 32, 33, 64, 65, 97):
            high = 1 << (width - 1)
            values = [None if i % 7 == 2 else rng.randrange(-high, high) for i in range(n)]
            packed = Numbers.from_values(iter(values))
            for lo, hi in [(-high, high), (None, -1), (1, None), (None, None), (5, 4),
                           (-1, 1), (high, 2 * high), (0, 0)]:
                ids = [i for i, v in enumerate(values)
                       if v is not None and (lo is None or v >= lo) and (hi is None or v <= hi)]
                keep = packed.between(lo, hi)
                check(list(positions(keep)) == ids, (n, width, lo, hi))
                check(packed.total(keep) == sum(values[i] for i in ids), "signed total")
                tested += 1
            mask = rng.getrandbits(n)
            want = sum(v for i, v in enumerate(values) if mask >> i & 1 and v is not None)
            check(packed.total(mask) == want, "missing or masked signed values")
    return tested


def weighted():
    rng = Random(200)
    count = 0
    choices = [False, 0, True, 1, "1", None, "", "red"]
    for n in (0, 1, 7, 8, 9, 63, 64, 65, 255, 256, 257, 769):
        rows = []
        for i in range(n):
            row = dict(code=rng.choice(choices), unit=i, check=rng.choice([True, False, None]),
                       opt=rng.choice([True, False]), delta=rng.randrange(-10, 11),
                       units=rng.choice([0, 1, 2**79 + 11, rng.randrange(256)]))
            if i % 11 == 0:
                row.pop("check")
                row.pop("code")
            rows.append(row)
        for w in (None, "units"):
            idx = Bulk.from_rows(iter(rows), fields=["code", "unit"], metrics=["check", "opt"],
                                 numbers=["delta"], weight=w)
            check(idx.universe == (1 << n) - 1, "wrong universe")
            if n:
                check(idx.match("unit", n - 1) == 1 << (n - 1), "rare category")
            for v in choices:
                ids = [i for i, r in enumerate(rows) if type(r.get("code")) is type(v)
                       and r.get("code") == v]
                check(list(positions(idx.match("code", v))) == ids, "typed equality")
            masks_by_name = {"all": idx.universe, "empty": idx.select({"code": []})}
            ids_by_name = {"all": list(range(n)), "empty": []}
            for j in range(6):
                key = str(j)
                masks_by_name[key] = idx.select({"code": [True, "1", None, True]},
                                                 exclude={"unit": j}, ranges={"delta": [-j, j]})
                ids_by_name[key] = [i for i, r in enumerate(rows) if
                                    (r.get("code") is True or r.get("code") is None
                                     or r.get("code") == "1") and i != j and -j <= r["delta"] <= j]
            report = idx.summarize_many({a: idx.metric(a) for a in ("check", "opt")}, masks_by_name)
            for label, ids in ids_by_name.items():
                check(list(positions(masks_by_name[label])) == ids, "combined query")
                for metric in ("check", "opt"):
                    outcome = [[], [], []]
                    for i in ids:
                        v = rows[i].get(metric)
                        outcome[0 if v is True else 1 if v is False else 2].append(
                            rows[i][w] if w else 1)
                    want = (tuple(map(len, outcome)), tuple(map(sum, outcome)))
                    check(report[label][metric] == want, ("bad report", label, metric, n))
                    check(idx.summarize(idx.metric(metric), masks_by_name[label]) == want,
                          "single vs multiple report")
                    count += 1
    idx = Bulk.from_rows([{"w": 0}, {"w": 0}], weight="w")
    check(idx.summarize(Vote(2, 1, 2)).weight == (0, 0, 0), "all zero weights")
    return count


def _refill(records, proxy=False):
    """Simulate a reader reusing one row buffer, optionally through a view."""
    buffer = {}
    row = MappingProxyType(buffer) if proxy else buffer
    for record in records:
        buffer.clear()
        buffer.update(record)
        yield row


def streamed_rows():
    records = [dict(tag=True, flag=True, delta=-7, w=1),
               dict(tag=1, flag=False, delta=3, w=3), dict(w=5)]

    class Reader(list):
        def __iter__(self):
            return _refill(super().__iter__(), proxy=True)

    for source in (records, tuple(records), _refill(records),
                   _refill(records, proxy=True), Reader(records)):
        idx = Bulk.from_rows(source, fields=iter(["tag", "flag"]), metrics=["flag"],
                             numbers=iter(["delta", "w"]), weight="w")
        check(idx.n == 3 and idx.universe == 7, "stream length")
        check([idx.match("tag", x) for x in (True, 1, None)] == [1, 2, 4],
              "streamed categories")
        check(idx.match("flag", False) == 2, "category also read as a metric")
        check(idx.number("delta").between() == 3 and idx.number("delta").total(7) == -4,
              "streamed signed numbers")
        check(idx.summarize(idx.metric("flag")) == ((1, 1, 1), (1, 3, 5)),
              "streamed metric and weights")
    check(Bulk.from_rows(_refill(records)).n == 3, "stream without requested columns")


def fixtures():
    path = HERE / "examples"
    with (path / "rows.jsonl").open(encoding="utf-8") as rows:
        records = list(score.read_lines(rows))
    plan = json.loads((path / "plan.json").read_text(encoding="utf-8"))
    expected = json.loads((path / "expected.json").read_text(encoding="utf-8"))
    check(score.evaluate(records, plan) == expected, "example output")
    nested = {"metrics": ["color_ok", "label_ok"], "cohorts": {"all": {}},
              "rules": {"nested": {"at_least": 2, "of": ["color_ok", {"not": "label_ok"}]}}}
    check(score.evaluate(records, nested)["all"]["nested"]["rows"] ==
          {"yes": 1, "no": 4, "unknown": 1}, "nested rule")


def benchmark_oracles():
    checked = 0
    for seed in range(7):
        rows = bench.records(13 + seed * 37, seed)
        broad, narrow, fixed = bench.queries(rows, 17, seed)
        ordinary = [bench.Buckets(rows), bench.Ordered(rows), bench.Packed(rows),
                    bench.Hybrid(rows), bench.Hybrid(rows, cutoff=0), bench.SortedBits(rows)]
        controls = [bench.Prefix(rows), bench.Packed(rows, True), bench.Hybrid(rows, True)]
        for batch in (broad, narrow, fixed):
            for q in batch:
                flags = [f for i, f in enumerate(bench.FLAGS) if q.columns >> i & 1]
                groups = [[], [], []]
                for row in rows:
                    if (q.zone != row["zone"] or q.excluded_kind == row["kind"] or
                            not q.lo <= row["delta"] <= q.hi):
                        continue
                    y = literal([row[f] for f in flags], q.k)
                    groups[0 if y is True else 1 if y is False else 2].append(row["units"])
                expected = (tuple(map(len, groups)), tuple(map(sum, groups)))
                check(bench.direct(rows, q) == expected, ("one-shot", q))
                checked += 1
                for engine in ordinary + (controls if batch is fixed else []):
                    check(engine.query(q) == expected, (type(engine).__name__, q))
                    checked += 1
    return checked



def window_cases():
    rng = Random(713)
    count = 0
    for width, n in [(1, 0), (2, 7), (7, 137), (12, 513), (65, 1031)]:
        fields = [f"v{i}" for i in range(width)]
        rows = []
        for i in range(n):
            row = {f: rng.choice([False, True, None]) for f in fields}
            row.update(part=rng.choice([False, 0, "0", None]),
                       tag=rng.choice([True, 1, "1", None]),
                       w=rng.choice([0, 1, 2 ** 73 + 3]),
                       key=None if i % 23 == 0 else rng.randrange(-5, 6))
            rows.append(row)
        base = dict(order="key", metrics=fields, partition="part", tag="tag", weight="w")
        methods = [bench.Windows(rows, cutoff=c, **base) for c in (0, 96, n + 1)]
        for _ in range(20):
            selected = rng.sample(fields, rng.randrange(width + 1))
            k = rng.randint(-1, len(selected) + 1)
            zone = rng.choice([False, 0, "0", None, "unused"])
            excluded = rng.choices([True, 1, "1", None], k=rng.randrange(5))
            lo, hi = rng.choice([None, -4, -1, 2]), rng.choice([None, 4, 3, -3])
            spec = dict(partition=zone, exclude=excluded, low=lo, high=hi)
            bins = [[], [], []]
            for row in rows:
                if type(row["part"]) != type(zone) or row["part"] != zone:
                    continue
                if any(type(row["tag"]) == type(t) and row["tag"] == t for t in excluded):
                    continue
                v = row["key"]
                if v is None or (lo is not None and v < lo) or (hi is not None and v > hi):
                    continue
                result = literal([row[f] for f in selected], k)
                bins[0 if result is True else 1 if result is False else 2].append(row["w"])
            want = (tuple(map(len, bins)), tuple(map(sum, bins)))
            for engine in methods:
                # The bit order is fixed by the constructor even when the
                # caller supplies names in a different order.
                bits = engine.columns(selected)
                check(engine.query(k, selected, **spec) == want, ("window", width, n, spec))
                check(engine.query(k, bits, **spec) == want, ("window mask", width, n, spec))
                frozen = engine.freeze(k, selected)
                check(frozen.query(**spec) == want, ("frozen", width, n, spec))
                count += 3

    # A broad window with only three eligible rows forces sparse retirement.
    sample = [{"key": i, "tag": 1 if i < 512 else i, "ok": i % 2 == 1}
              for i in range(515)]
    db = bench.Windows(sample, order="key", metrics=["ok"], tag="tag")
    check(db.query(1, exclude=[1, 1]) == ((1, 2, 0), (1, 2, 0)), "few survivors")
    check(db.query(1, exclude=[514]) == ((257, 257, 0), (257, 257, 0)), "rare exclusion")
    check(db.freeze(1).query(low=5, high=4) == ((0,) * 3,) * 2, "empty interval")
    return count + 3



def facet_cases():
    rng = Random(141)
    checked = 0
    # An integer code enumerates every assignment of wildcard/false/true.
    # Reverse the digit order for the independent list-based oracle.
    for width in range(6):
        names = tuple(str(j) for j in range(width))
        states = [x[::-1] for x in product([None, False, True], repeat=width)]
        exact, rows, triples = [], [], []
        for values in states:
            copies = rng.randrange(4)
            weight = 0
            for _ in range(copies):
                w = rng.choice([0, 1, 127, 2 ** 101 + rng.randrange(128)])
                row = {name: v for name, v in zip(names, values) if v is not None}
                row["w"] = w
                rows.append(row)
                yes = sum(1 << j for j, v in enumerate(values) if v is True)
                no = sum(1 << j for j, v in enumerate(values) if v is False)
                triples.append((yes, no, w))
                weight += w
            exact.append((copies, weight))
        cube = Facets(rows, fields=names, weight="w")
        codes = Facets.from_codes(names, triples)
        histogram = Facets.from_histogram(names, exact)
        control = bench_facets.Subsets(width, triples)
        scalar = bench_facets.SliceFacets.from_codes(names, triples)
        full = list(cube.all())
        check(full == list(histogram.all()) == list(codes.all()) == list(scalar.all()),
              ("inconsistent facet tables", width))
        for slot, values in enumerate(states):
            required = {name: v for name, v in zip(names, values) if v is not None}
            keep = [row for row in rows if all(row.get(k) is v for k, v in required.items())]
            yes = sum(1 << j for j, v in enumerate(values) if v is True)
            no = sum(1 << j for j, v in enumerate(values) if v is False)
            expected = (len(keep), sum(row["w"] for row in keep))
            check(full[slot] == cube.where(required) == cube.query(yes, no) ==
                  control.query(yes, no) == expected, (width, values))
            checked += 1
            for name in names:
                bins = [[row["w"] for row in keep if row.get(name) is v]
                        for v in (True, False, None)]
                want = (tuple(map(len, bins)), tuple(map(sum, bins)))
                check(want == cube.split(name, yes, no), ("split", name, values))
                checked += 1

    for bits in (0, 1, 7, 8, 14, 16, 30, 32, 64, 128, 255):
        power = 1 << bits
        # Entire mass in one cell and a carry exactly at a power of two.
        a = Facets.from_histogram(["x"], [(0, 0), (1, power), (power - 1, 0)])
        check(a.query() == (power, power) and a.query(0, 1) == (1, power),
              ("facet carry", bits))
        checked += 1
    empty = Facets([], fields=["a", "b", "c"])
    check(list(empty.all()) == [(0, 0)] * 27, "empty facets")
    return checked + 1


def invalid():
    idx = Bulk.from_rows([{"id": 5}], fields=["id"])
    window = bench.Windows([], metrics=["ok"], order="x")
    cube = Facets([], fields=["a"])
    bad = [
        lambda: list(score.read_lines(['{"ignored":NaN}'])),
        lambda: list(score.read_lines(['{"ignored":Infinity}'])),
        lambda: Facets([], fields=list("abcdefghijk")),
        lambda: Facets([], fields=["x", "x"]),
        lambda: Facets([{"x": 0}], fields=["x"]),
        lambda: Facets.from_codes(["x"], [(1, 1, 0)]),
        lambda: Facets.from_codes(["x"], [(0, 0, -1)]),
        lambda: Facets.from_histogram(["x"], [(0, 1)] * 3),
        lambda: Facets.from_histogram(["x"], [(0, 0)] * 2),
        lambda: Facets.from_histogram(["x"], [(0, 0)] * 4),
        lambda: cube.query(1, 1), lambda: cube.query(2),
        lambda: cube.where({"a": None}), lambda: cube.split("b"),
        lambda: window.query(1, 2), lambda: window.query(False),
        lambda: window.query(1, ["ok", "ok"]), lambda: window.query(1, partition=0),
        lambda: window.query(1, exclude=[0]), lambda: window.freeze(1).query(high=1.5),
        lambda: bench.Windows([{"x": 1, "ok": 1}], order="x", metrics=["ok"]),
        lambda: bench.Windows([{"x": 1}], order="x", metrics=["ok"], weight="w"),
        lambda: bench.Windows([], order="x", metrics=["ok"], cutoff=-1),
        lambda: Vote(1, 1, 1), lambda: Vote(1, 2, 0), lambda: Vote(-1, 0, 0),
        lambda: Vote(1, 0, -1), lambda: Vote(0, True, 0),
        lambda: Vote(2, 0, 0) | Vote(3, 0, 0), lambda: Ballot([]),
        lambda: Ballot([Vote(1, 1, 0), Vote(0, 0, 0)]),
        lambda: idx.select({"missing": []}), lambda: idx.match("id", 5.0),
        lambda: idx.summarize(Vote(1, 0, 1), 2), lambda: idx.summarize(Vote(2, 0, 0)),
        lambda: Bulk.from_rows([3]), lambda: Bulk.from_rows([{"x": 0}], metrics=["x"]),
        lambda: Bulk.from_rows([{"x": -1}], weight="x"), lambda: Bulk.from_rows([{}], weight="x"),
        lambda: Bulk.from_rows([{"x": True}], weight="x"),
        lambda: Bulk.from_rows([{"x": []}], fields=["x"]),
        lambda: Bulk.from_rows(iter([{}, 3])),
        lambda: Bulk.from_rows(_refill([{"x": 0}, {"x": True}]), metrics=["x"]),
        lambda: Bulk.from_rows(_refill([{"x": []}, {"x": "ok"}]), fields=["x"]),
        lambda: Bulk.from_rows(_refill([{}, {"w": 1}]), weight="w"),
        lambda: Bulk.from_rows(_refill([{"w": -1}, {"w": 1}]), weight="w"),
        lambda: Bulk.from_rows([], fields=["id", "id"]),
        lambda: Numbers.from_values([None, 3.5]), lambda: Numbers(2, 1, 0, (2,)),
        lambda: list(positions(-1)), lambda: list(score.read_lines(['{"x":1,"x":2}'])),
        lambda: score.evaluate([], {"cohorts": {}, "rules": {}, "extra": 1}),
        lambda: score.evaluate([], {"cohorts": {"x": {"ranges": {"a": [1]}}}, "rules": {}}),
    ]
    for i, fn in enumerate(bad):
        try:
            fn()
        except (ValueError, KeyError, TypeError):
            continue
        raise AssertionError(f"malformed case {i} accepted")
    return len(bad)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extras", action="store_true", help="also check the two Python subpackages")
    options = parser.parse_args()
    print("Three-valued threshold decisions", flags())
    print("Signed interval and total checks", numbers())
    print("Exact reports", weighted())
    streamed_rows()
    print("Streamed and reused mappings passed")
    fixtures()
    print("Example and nested expressions passed")
    print("Independent benchmark comparisons", benchmark_oracles())
    print("Window queries", window_cases())
    print("Wildcard totals and breakdowns", facet_cases())
    print("Invalid inputs rejected", invalid())
    if options.extras:
        for name in ("pairwise", "topk"):
            subprocess.run([sys.executable, "-B", "check.py"], check=True, cwd=HERE / name)


if __name__ == "__main__":
    main()
