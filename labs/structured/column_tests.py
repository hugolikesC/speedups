"""Independent differential checks for columnpack and indexed, Python 3.10+.

Run python3 -B column_tests.py. The oracle uses literal ordered JSON to
distinguish 1, True, 1.0, -0.0, 0.0 and objects with different key orders.
All file operations use seekable in-memory byte streams.
"""
from collections import Counter
from io import BytesIO
from itertools import islice
import json
import random
import sys
import zlib

if __package__:
    from . import columnpack as cp, indexed, samples
else:
    import columnpack as cp
    import indexed
    import samples


def _literal(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def _raises(kind, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except kind:
        return
    raise AssertionError((fn, args, "expected", kind))


_BIG = 2**511+37
_ATOMS = (None, False, True, 0, 1, 0.0, -0.0, 1.0, 5e-324, -1.2e308, "",
          "é", "e\u0301", "🙂\n零", "مرحبا", "০", "\0", "p", [], {},
          [0, False], {"a": -0.0, "b": 1}, {"b": 1, "a": -0.0})


def _check_table(table, rows):
    n = len(rows)
    keys = list(rows[0]) if n else []
    assert len(table) == n and list(table.columns) == keys
    assert _literal(list(table.records())) == _literal(rows)
    for proj in ([], keys[::-1], keys[1::2]):
        expected = [{k: row[k] for k in proj} for row in rows]
        assert _literal(list(table.records(iter(proj)))) == _literal(expected)
        if n:
            for i in {0, n//2, n-1}:
                assert _literal(table.row(i, iter(proj))) == _literal(expected[i])
    for i in (-1, n, False, 1.0):
        _raises(IndexError, table.row, i)
    if keys:
        duplicate = [keys[0]]*2
        _raises(ValueError, table.row, 0, duplicate)
        _raises(ValueError, lambda: list(table.records(duplicate)))
        _raises(KeyError, table.row, 0, ["absent"])
        _raises(KeyError, lambda: list(table.records(["absent"])))
    for key in keys:
        col = table[key]
        expected = [r[key] for r in rows]
        assert _literal(list(col)) == _literal(expected)
        assert _literal([col[i] for i in reversed(range(n))]) == _literal(expected[::-1])
        for i in (-1, n, True, 0.0):
            _raises(IndexError, col.__getitem__, i)
        totals = Counter(map(_literal, expected))
        for probe in (*expected[:4], expected[-1], 0, 0.0, -0.0, False, None, _BIG):
            assert col.count(probe) == totals[_literal(probe)], (key, probe)
        if all(type(v) is int for v in expected):
            assert col.sum_int() == sum(expected)
        else:
            _raises(TypeError, col.sum_int)


def _roundtrip(rows):
    before = _literal(rows)
    wire = _literal(cp.encode(rows))
    assert _literal(rows) == before and _literal(cp.encode(rows)) == wire
    parsed = json.loads(wire)
    limit = len(rows)*max(1, len(rows[0]) if rows else 0)
    assert _literal(cp.decode(parsed, max_cells=limit)) == before
    if limit:
        _raises(ValueError, cp.decode, parsed, max_cells=limit-1)
    _check_table(cp.Table(parsed), rows)
    assert _literal(parsed) == wire


def _direct():
    # Every operation appears on the wire regardless of the encoder's
    # size-based choices. Short final periods and unused entries are legal.
    n = 11
    raw = list(_ATOMS[:11])
    delta = [_BIG, -2*_BIG, _BIG+1, -1, 0, _BIG, 12, -1, -_BIG, 2, 17]
    pool = [1, True, 1.0, -0.0, 0.0, {"a": 3}]
    codes = "01234543210"
    specs = {
        "v": ["v", *raw], "定数": ["=", {"x": [1, False]}],
        "negative": ["+", _BIG, -2*_BIG], "constant": ["+", 0, 0],
        "serial": ["s", "ن-", 1007, -9, 4, "🔺"],
        "period": ["p", 3, "A", "B", "C"],
        "runs": ["r", 1, True, 8, 1.0, 2, 1],
        "exceptions": ["m", [], 0, "a", 9, "b", 10, "c"],
        "digits": ["d", pool, codes],
        "flags": ["b", "4a1"], "short flags": ["b", "1"],
        "delta": ["t", *delta],
        "unused": ["d", [8, False], "0"*n],
        "overridden": ["m", False, *(x for i in range(n) for x in (i, i))],
    }
    rows = [{
        "v": raw[i], "定数": {"x": [1, False]},
        "negative": _BIG-2*_BIG*i, "constant": 0,
        "serial": f"ن-{1007-9*i:04d}🔺", "period": "ABC"[i//3 % 3],
        "runs": True if i == 0 else 1.0 if i < 9 else 1,
        "exceptions": {0: "a", 9: "b", 10: "c"}.get(i, []),
        "digits": pool[int(codes[i])],
        "flags": i in (0, 5, 7, 10), "short flags": i == 0,
        "delta": sum(delta[:i+1]),
        "unused": 8, "overridden": i,
    } for i in range(n)]
    wire = json.loads(_literal([n, specs]))
    _check_table(cp.Table(wire), rows)
    snapshot = _literal(wire)
    decoded = cp.decode(wire)
    decoded[0]["定数"]["x"].append(None)
    decoded[1]["exceptions"].append(5)
    assert decoded[1]["定数"]["x"] == [1, False] and decoded[2]["exceptions"] == []
    assert _literal(wire) == snapshot
    _roundtrip(rows)


def _random_rows(rng):
    n = rng.randrange(1, 17)
    keys = rng.sample(["", "μ", "م", "\0", "a", "b", "1", "x\ny"], rng.randrange(1, 5))
    rows = [{} for _ in range(n)]
    for key in keys:
        kind = rng.randrange(7)
        a, step = rng.randrange(5000), rng.randrange(-20, 21)
        pool = rng.sample(_ATOMS, 3)
        for i, row in enumerate(rows):
            if kind == 0:
                v = _BIG + a+i*step
            elif kind == 1:
                v = rng.choice(pool)
            elif kind == 2:
                v = pool[(i//2) % 3]
            elif kind == 3:
                v = f"路-{a+i:04d}-Δ"
            elif kind == 4:
                v = {"β": [i, rng.choice(_ATOMS)]}
            elif kind == 5:
                v = _BIG + rng.randrange(-200, 201)
            else:
                v = pool[1] if i == a % n else pool[0]
            row[key] = v
    return rows


def _malformed():
    for rows in ({}, [3], [{"a": 1}, {}], [{"a": 1, "b": 2}, {"b": 1, "a": 2}]):
        _raises(ValueError, cp.encode, rows)
    for wire in ([], {}, [1], [1, {}, []], [0, {"x": ["=", None]}],
                 [-1, {}], [True, {}], [0.0, {}], [2, []], [2, {0: ["=", 1]}]):
        _raises(ValueError, cp.Table, wire)
    for spec in [
        [], "v", [False], ["?"], ["v", 1], ["v", 1, 2, 3], ["="], ["=", 1, 2],
        ["+", 0, True], ["+", 1.0, 0], ["+", 0], ["t", 1], ["t", 1, False],
        ["s", "", 0, -1, 3, ""], ["s", "", 5, 3, 129, ""],
        ["s", 0, 1, 0, 2, ""], ["s", "", -1, 1, 1, ""],
        ["p", 0, 7], ["p", 1, 2, 3, 4], ["p", 2, 1, 2], ["p", True, 7],
        ["r", 1, "A"], ["r", 2, 1, 0, 2], ["r", True, 2, 1, 3],
        ["r", 1, 1, 1], ["m", 0, 0], ["m", 0, -1, 1], ["m", 0, 2, "a"],
        ["m", 0, 0, 1, 0, 2], ["m", 0, 1, 1, 0, 2], ["m", 0, False, 1],
        ["d", [1], "01"], ["d", [1], "0"], ["d", [0]*11, "00"],
        ["d", [1], "٠٠"], ["d", [], ""], ["d", [1], [0, 0]],
        ["b"], ["b", 1], ["b", ""], ["b", "4"], ["b", "00"],
        ["b", "1", 1], ["b", "-1"], ["b", "٢"], ["b", "g"],
    ]:
        _raises(ValueError, cp.Table, [2, {"x": spec}])
    _raises(ValueError, cp.Table, [4, {"x": ["b", "A"]}])


def _flags():
    n = 39
    flags = [(i*i+3*i+5) % 13 <= 6 for i in range(n)]
    values = [False, 0.0, -0.0, 0, True, 1, 1.0]
    rows = [{"flag": f, "typed": values[i % len(values)]} for i, f in enumerate(flags)]
    wire = cp.encode(rows)
    bits = sum(1 << i for i, value in enumerate(flags) if value)
    assert wire[1]["flag"] == ["b", format(bits, "x")]
    assert wire[1]["typed"][0] != "b"
    for table in (cp.Table(wire), indexed.IndexedTable(indexed.frame(wire))):
        _check_table(table, rows)
        for value in values:
            assert table["flag"].count(value) == sum(v is value for v in flags)
            assert table["typed"].count(value) == sum(
                _literal(r["typed"]) == _literal(value) for r in rows)


def _integer_boundary():
    # Each literal fits the current decimal conversion guard. The optional
    # first difference between the two signed values needs one extra digit.
    digits = getattr(sys, "get_int_max_str_digits", lambda: 0)()
    if 0 < digits <= 5000:
        bound = 10**digits-1
        rows = [{"a": bound, "b": -bound}, {"a": -bound, "b": bound}]
        encoded = _literal(cp.encode(rows))
        assert _literal(cp.decode(json.loads(encoded))) == _literal(rows)


def _deep_cells():
    # A recursive deepcopy can use two interpreter frames per list.
    depth = min(550, sys.getrecursionlimit()//2 + 20)
    cell = {"mutable": [1]}
    for _ in range(depth):
        cell = [cell]
    rows = [{"cell": cell}, {"cell": cell}]
    raw = _literal(rows)
    wire = json.loads(_literal(cp.encode(rows)))
    for t in (cp.Table(wire), indexed.IndexedTable(indexed.frame(wire))):
        fresh = list(t.records())
        assert _literal(fresh) == raw
        inner = fresh[0]["cell"]
        for _ in range(depth):
            inner = inner[0]
        inner["mutable"].append(False)
        assert _literal(fresh[1]) == _literal(rows[1])
        assert _literal(t.row(0)) == _literal(rows[0])


class _Meter(BytesIO):
    received = 0

    def read(self, n=-1):
        data = super().read(n)
        self.received += len(data)
        return data

    def readline(self, n=-1):
        data = super().readline(n)
        self.received += len(data)
        return data


def _indexed():
    rows = [{"\n🟩": i*5, "温": i % 4, "large": {"data": "ζ"*180}}
            for i in range(14)]
    for compress in (False, True):
        blob = indexed.build(rows, compress=compress)
        header, _, body = blob[len(indexed.MAGIC):].partition(b"\n")
        n, directory = json.loads(header)
        assert n == len(rows) and (directory["large"] < 0) == compress
        start = len(blob)-len(body)
        _raises(ValueError, indexed.IndexedTable, blob, max_cells=3*n-1)
        for source in (blob, _Meter(blob)):
            t = indexed.IndexedTable(source, max_cells=3*n)
            assert t.bytes_read == start and list(t.columns) == list(rows[0])
            assert list(t.records([])) == [{} for _ in rows] and t.bytes_read == start
            assert list(t.records(["温"])) == [{"温": row["温"]} for row in rows]
            subset = start + abs(directory["温"])
            assert t.bytes_read == subset
            assert t.row(3, ["温"]) == {"温": 3} and t.bytes_read == subset
            if isinstance(source, _Meter):
                assert source.received == subset
            t.check()
            _check_table(t, rows)
            assert t.bytes_read == len(blob)
            if isinstance(source, _Meter):
                assert source.received == len(blob) and not source.closed
        # An unread malformed column must remain unobserved by a projection.
        damaged = blob[:-1]+bytes([blob[-1] ^ 255])
        partial = indexed.IndexedTable(damaged)
        assert partial["温"].sum_int() == sum(r["温"] for r in rows)
        _raises(ValueError, partial.check)
    magic = indexed.MAGIC
    for bad in (b"", b"BAD\n", magic+b"[1,{}]", blob[:-1], blob+b"x",
                magic+b"[false,{}]\n", magic+b'[1,{"a":0}]\n',
                magic+b'[1,{"a":true}]\nx', magic+b'[1,{"a":1,"a":1}]\nx'):
        for source in (bad, BytesIO(bad)):
            _raises(ValueError, indexed.IndexedTable, source)
    raw = zlib.compress(b'["=",false]')
    for bad in (raw[:-1], raw+raw, raw+b"\0", b""):
        _raises(ValueError, indexed.inflate, bad)


def _virtual_prefix():
    """Read two rows even when a count cannot fit in a platform index."""
    n = sys.maxsize + 1
    wire = [n, {"periodic": ["p", 1, "A", "B"],
                "constant": ["=", {"k": [True]}],
                "run": ["r", n, 3],
                "sparse": ["m", [], n-1, 12],
                "bits": ["b", "1"],
                "slope": ["+", 7, 0],
                "serial": ["s", "id", 0, 1, 2, ""]}]
    for table in (cp.Table(wire), indexed.IndexedTable(indexed.frame(wire))):
        assert table.n == n
        first, second = islice(table.records(), 2)
        assert first == table.row(0) and second == table.row(1)
        assert first["periodic"] == "A" and second["periodic"] == "B"
        assert first["bits"] is True and second["bits"] is False
        first["constant"]["k"].clear()
        first["sparse"].append(1)
        assert second["constant"] == table.row(0)["constant"] == {"k": [True]}
        assert second["sparse"] == table.row(0)["sparse"] == []
        assert table.row(n-1, ["periodic", "sparse", "serial"]) == {
            "periodic": "B", "sparse": 12, "serial": "id" + str(n-1)}


def run_tests():
    if not __debug__:
        raise RuntimeError("enable assertions")
    _direct()
    _flags()
    _integer_boundary()
    _virtual_prefix()
    _deep_cells()
    _malformed()
    _indexed()
    for rows in ([], [{}], [{}, {}], [{"v": v} for v in _ATOMS]):
        _roundtrip(rows)
    for rows in samples.cases().values():
        if cp.applicable(rows):
            _roundtrip(rows)
    rng = random.Random(20261212)
    for _ in range(72):
        _roundtrip(_random_rows(rng))


if __name__ == "__main__":
    run_tests()
    print("columnpack and indexed tests passed, all ten operations and 72 seeded tables")
