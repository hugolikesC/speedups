"""Independent scan checks for the native query planner."""

from operator import eq, ne, lt, le, gt, ge
from random import Random
from sys import hash_info

if __package__:
    from .grouping import TooManyGroups
    from .table import Table
else:
    from grouping import TooManyGroups
    from table import Table


OPS = {"eq": eq, "ne": ne, "lt": lt, "le": le, "gt": gt, "ge": ge}
SCHEMA = {"time": int, "batch": int, "team": str, "active": bool, "cost": int}
WINDOWS = (("team", "cost"), ("batch", None), ("active", "cost"), ("team", None))


def _matches(row, where):
    return all(OPS[op](row[key], value) for key, op, value in where)


def _expect(rows, where, columns, limit):
    selected = [r for r in rows if _matches(r, where)]
    return [{k: r[k] for k in columns} for r in selected[:limit]]


def _group(rows, where, key, total):
    selected = [r for r in rows if _matches(r, where)]
    keys = []
    for row in selected:
        if row[key] not in keys:
            keys.append(row[key])
    result = []
    for value in keys:
        members = [r for r in selected if r[key] == value]
        record = {"key": value, "count": len(members)}
        if total is not None:
            record["sum"] = sum(r[total] for r in members)
        result.append(record)
    return result


def _same(actual, expected):
    assert type(actual) is list and len(actual) == len(expected)
    for row, want in zip(actual, expected):
        assert type(row) is dict and list(row) == list(want)
        assert all(type(row[k]) is type(want[k]) and row[k] == want[k] for k in want)


def _raises(exc, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except exc:
        return
    raise AssertionError(f"Expected {exc.__name__} from {fn!r}")


def _data(rng, n):
    teams = ("", "x", "X", "é", "e\u0301", "東京", "💡", "a\0b")
    return [
        {
            "time": i // 3 - 6,
            "batch": i // 8,
            "team": rng.choice(teams),
            "active": rng.getrandbits(1) == 1,
            "cost": rng.choice((rng.randrange(-50, 51), hash_info.modulus * i, -(1 << 300))),
        }
        for i in range(n)
    ]


def _make(rows, **config):
    defaults = dict(indexed=("team", "active", "cost"), monotone=("time", "batch"),
                    windows=WINDOWS)
    return Table(rows, schema=SCHEMA, **(defaults | config))


def _queries(rng, rows):
    yield []
    yield [("time", "eq", -6), ("batch", "lt", 2)]
    yield [("time", "gt", 2), ("time", "le", 2)]
    yield [("batch", "eq", 3), ("time", "ne", 1), ("team", "ne", "é")]
    yield [("team", "eq", "x"), ("active", "ne", False), ("time", "ge", 4)]
    yield [("time", "lt", -4)] * 1500
    yield [("cost", "le", 1 << 400)] * 1500
    for trial in range(100):
        result = []
        for _ in range(rng.randrange(1, 7)):
            field = rng.choice(("time", "batch") if trial % 3 == 0 else list(SCHEMA))
            op = rng.choice(list(OPS) if SCHEMA[field] is int else ["eq", "ne"])
            source = rng.choice(rows or _data(rng, 1))
            value = source[field]
            if type(value) is int and rng.random() < 0.35:
                value += rng.choice((-1000, -1, 1, 1000))
            result.append((field, op, value))
        yield result


def _differential():
    rng = Random(0xACCE1)
    comparisons = 0
    for n in (0, 1, 5, 19, 72, 113):
        rows = _data(rng, n)
        tables = [
            _make(rows), _make(rows, windows=()), _make(rows, indexed=(), monotone=()),
            Table(iter(rows), schema=SCHEMA), _make(rows, ranged=("cost",)),
            _make(rows, indexed=("active",), monotone=(), ranged=("cost", "time", "batch")),
            _make(rows, bitmap=("team", "active", "batch"), ranged=("cost",)),
        ]
        for where in _queries(rng, rows):
            columns = rng.sample(list(SCHEMA), rng.randint(1, len(SCHEMA)))
            limit = rng.choice((None, 0, 1, 10, 99, 1 << 200))
            expected = _expect(rows, where, columns, limit)
            matched = sum(_matches(row, where) for row in rows)
            key, total = rng.choice(WINDOWS + (("cost", "time"), ("batch", "batch")))
            grouped = _group(rows, where, key, total)
            cap = rng.choice((None, 0, 1, 2, 7, len(grouped), 1 << 200))
            for table in tables:
                plan = table.prepare_filter(where=where, select=columns, limit=limit)
                _same(plan.execute(), expected)
                _same(list(plan.iter_rows()), expected)
                groups = table.prepare_group(key, total, where=where, max_groups=cap)
                if cap is not None and len(grouped) > cap:
                    _raises(TooManyGroups, groups.execute)
                else:
                    _same(groups.execute(), grouped)
                counts = table.prepare_count(where=where)
                assert counts.execute() == matched
                assert type(counts.execute()) is int
                assert table.count(where=where) == matched
                comparisons += 5
    return comparisons


def _boundaries():
    rows = _data(Random(1), 41)
    table = _make(rows)
    for specs in ((("team", "cost"),), (("team", None), ("team", "cost"))):
        table_counts = _make(rows, windows=specs)
        for start in (0, 2, 7):
            predicates = [("time", "ge", start)]
            counts = table_counts.prepare_group("team", where=predicates)
            assert counts.uses_window_index
            _same(counts.execute(), _group(rows, predicates, "team", None))
    cases = 0
    for op in OPS:
        for value in range(-8, 10):
            for second in ("eq", "ge", "le"):
                where = [("time", op, value), ("batch", second, 2)]
                plan = table.prepare_group("team", "cost", where=where)
                if op != "ne":
                    assert plan.uses_window_index
                _same(plan.execute(), _group(rows, where, "team", "cost"))
                _same(table.filter(where=where), _expect(rows, where, SCHEMA, None))
                cases += 2
    return cases


def _interval_plans():
    rows = _data(Random(10), 512)
    for i, row in enumerate(rows):
        row["active"] = 8 <= i < 152
        row["cost"] = i * 313 % 512
    table = _make(rows, ranged=("cost",))
    for where, use_prefix in (
        ([("active", "eq", True)], True),
        ([("active", "ne", False), ("time", "lt", 9)], True),
        ([("active", "eq", False)], False),
        ([("active", "eq", True), ("cost", "ge", 2)], False),
        ([("cost", "ge", 110), ("cost", "le", 116)], False),
        ([("cost", "gt", 600)], True),
    ):
        plan = table.prepare_group("team", "cost", where=where)
        assert plan.uses_window_index == use_prefix
        _same(plan.execute(), _group(rows, where, "team", "cost"))
    for i in range(0, 512, 31):
        where = [("active", "eq", True), ("cost", "gt", i), ("cost", "le", i + 9)]
        expected = _expect(rows, where, SCHEMA, 4)
        _same(table.filter(where=where, limit=4), expected)
        _same(table.group("team", where=where), _group(rows, where, "team", None))


def _counts():
    rows = _data(Random(118), 512)
    table = _make(rows, bitmap=("active", "team"), ranged=("cost",))
    assert table.count() == len(rows)
    where = [["time", "ge", 20], ["time", "lt", 130],
             ["active", "eq", True], ["team", "ne", "é"], ["team", "ne", "é"]]
    count = table.prepare_count(where=where)
    assert count.uses_bitmap
    wanted = sum(_matches(r, where) for r in rows)
    where[-1][2] = ""
    where[0].clear()
    where.clear()
    assert count.execute() == wanted
    fallback = table.prepare_count(where=[("cost", "ge", 0)])
    assert not fallback.uses_bitmap
    assert fallback.execute() == sum(r["cost"] >= 0 for r in rows)
    _raises(ValueError, _make, rows, bitmap=("time",))


def _isolation():
    rows = _data(Random(4), 120)
    originals = [r.copy() for r in rows]
    schema = SCHEMA.copy()
    window = [["team", "cost"]]
    names = ["cost", "team"]
    where = [["time", "ge", 3], ["time", "lt", 20]]
    table = Table(rows, schema=schema, monotone=["time"], windows=window)
    filters = table.prepare_filter(where=where, select=names)
    groups = table.prepare_group("team", "cost", where=where)
    expected = _expect(rows, where, names, None)
    totals = _group(rows, where, "team", "cost")
    rows[0].clear()
    rows[-1]["cost"] = 0
    for obj in (schema, rows, names, where[0], where[1], where, window[0], window):
        obj.clear()
    assert len(table) == len(originals)
    _same(table.filter(), originals)
    for plan, want in ((filters, expected), (groups, totals)):
        first = plan.execute()
        _same(first, want)
        for row in first:
            row.clear()
        first.clear()
        _same(plan.execute(), want)
    a, b = filters.iter_rows(), filters.iter_rows()
    assert next(a) == next(b) == expected[0]
    _same(list(a), expected[1:])
    _same(list(b), expected[1:])


def _invalid():
    for schema in ({}, {"x": float}, {"": int}, {0: int}, [], None):
        _raises(ValueError, Table, [], schema=schema)
    for bad_rows in ("", {}, b"", bytearray()):
        _raises(ValueError, Table, bad_rows, schema={"x": int})
    for row in ({"x": True}, {"x": 1.0}, {"x": None}, {}, {"x": 1, "extra": 2}, None):
        _raises(ValueError, Table, [row], schema={"x": int})
    rows = _data(Random(9), 20)
    _raises(ValueError, _make, rows[::-1])
    for options in (
        dict(bitmap=["missing"]), dict(bitmap=["team"]*2), dict(bitmap="team"),
        dict(ranged=["team"]), dict(ranged=["cost", "cost"]), dict(ranged=["bad"]),
        dict(monotone=["active"]), dict(monotone=["time", "time"]),
        dict(indexed=["missing"]), dict(indexed="team"), dict(indexed=["team"] * 2),
        dict(windows=[("cost", "active")]), dict(windows=[("team",)]),
        dict(windows=[("team", None)] * 2), dict(windows=[("missing", None)]),
    ):
        _raises(ValueError, _make, rows, **options)
    t = _make(rows)
    for bad in (
        ("time", "eq", False), ("active", "eq", 1), ("active", "gt", False),
        ("team", "le", "q"), ("time", "le", 1.0), ("cost", "lt", None),
        ("team", "unknown", "q"), ("missing", "eq", 1), ([], "eq", "x"),
        ("cost", [], 1), ("team", "eq"), [], None,
    ):
        where = [("time", "lt", -999), bad]
        _raises(ValueError, t.prepare_filter, where=where, limit=0)
        _raises(ValueError, t.prepare_count, where=where)
        _raises(ValueError, t.prepare_group, "team", "cost", where=where, max_groups=0)
    for columns in ([], ["team", "team"], ["x"], ["team", []], "team"):
        _raises(ValueError, t.filter, select=columns)
    for limit in (-1, 1.0, True, "5", []):
        _raises(ValueError, t.filter, limit=limit)
        _raises(ValueError, t.group, "team", max_groups=limit)
    for key, total in (("bad", None), ("team", "active"), ("team", "bad"), (None, "cost")):
        _raises(ValueError, t.group, key, total)


def run():
    if not __debug__:
        raise RuntimeError("Run the checks without -O")
    _invalid()
    _isolation()
    _interval_plans()
    _counts()
    return _differential() + _boundaries()


if __name__ == "__main__":
    print("Native query comparisons passed", run())
