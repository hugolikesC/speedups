"""In-memory tests for the JSONL snapshot and byte-bounded query stream."""
import json
from contextlib import redirect_stderr
from io import BytesIO, StringIO

if __package__:
    from .query import load_snapshot, main, serve
else:
    from query import load_snapshot, main, serve


HEADER = {"dataset": "sales.v1", "schema": {"t": "int", "team": "str", "active": "bool",
                                          "amount": "int"}}
INDEXED = dict(HEADER, indexed=["team"], monotone=["t"], windows=[["team", "amount"]])
ROW = dict(t=2, team="海", active=True, amount=8)
ROWS = [ROW, dict(ROW, team="Z", amount=-4), dict(ROW, t=3, active=False, amount=1)]
FILTER = dict(protocol="cascade.v1", dataset="sales.v1", tool="filter",
              args=dict(where=[["team", "eq", "海"]], select=["amount", "team"], limit=5))
GROUP = dict(FILTER, tool="group", args=dict(where=[], group_by="team", sum_field="amount"))
FILTERED = [{"amount": 8, "team": "海"}, {"amount": 1, "team": "海"}]
GROUPED = [{"key": "海", "count": 2, "sum": 9}, {"key": "Z", "count": 1, "sum": -4}]
BAD = {"error": "invalid_request"}


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _stream(*records):
    return BytesIO(b"\n".join(v if isinstance(v, bytes) else _json(v) for v in records))


class _BoundedInput(BytesIO):
    def readline(self, size=-1):
        if not 0 < size <= 16386:
            raise AssertionError("Unbounded request read")
        return super().readline(size)


def _check(snapshot, raw, *expected):
    target = BytesIO()
    serve(snapshot, _BoundedInput(raw), target)
    if target.getvalue() != b"".join(_json(result)+b"\n" for result in expected):
        raise AssertionError(f"Unexpected replies {target.getvalue()[:240]!r}")
    return len(expected)


def run():
    count = 0
    for args in (["snapshot"], ["snapshot", "--allow", "other"], ["snapshot", "--al", "filter"]):
        try:
            with redirect_stderr(StringIO()):
                main(args)
        except SystemExit as error:
            if error.code != 2:
                raise
            count += 1
        else:
            raise AssertionError("Expected explicit operation names")

    # Duplicate keys include escaped alternatives. Reject invalid rows before
    # accepting any queries, even if the malformed value would never match.
    headers = [b"", [], {}, dict(HEADER, enabled=["group"]), dict(HEADER, indexed="team"),
               dict(HEADER, schema={"x": "float"}), dict(HEADER, schema={"x": []}),
               dict(HEADER, monotone=["team"]), dict(HEADER, windows=[["team", "active"]]),
               dict(HEADER, ranged=["active"]), dict(HEADER, ranged=["amount"]*2),
               b'{"dataset":"a","schema":{"x":"int","\\u0078":"str"}}']
    bad_rows = [[], {}, b" ", b"\xff", dict(ROW, t=True), dict(ROW, active=1),
                dict(ROW, amount=2**53), dict(ROW, t=0), dict(ROW, other=False)]
    for token in (b"-0", b"NaN", b"1.0", b"2e0", b"1,\"amount\":2"):
        bad_rows.append(_json(ROW).replace(b'"amount":8', b'"amount":'+token))
    for data in ([_stream(h) for h in headers] +
                 [_stream(INDEXED, ROW, r) for r in bad_rows]):
        try:
            load_snapshot(data, ["filter"])
        except ValueError:
            count += 1
        else:
            raise AssertionError("Invalid snapshot accepted")

    snapshot = load_snapshot(_stream(INDEXED, *ROWS), ["filter", "group"])
    f, g = _json(FILTER), _json(GROUP)
    empty = _json(dict(FILTER, args=dict(FILTER["args"], limit=0)))
    wrong = _json(dict(FILTER, dataset="sales.v2"))
    count += _check(snapshot, f+b"\r\n"+wrong+b"\n"+empty+b"\n"+g,
                    FILTERED, {"error": "wrong_dataset"}, [], GROUPED)
    count += _check(snapshot, b"\n\xff\n{}\n"+f+b"\n", BAD, BAD, BAD, FILTERED)
    exact = f.ljust(16384)
    count += _check(snapshot, exact+b"\n"+exact+b"\r\n"+exact+b" \n"+g,
                    FILTERED, FILTERED, BAD, GROUPED)
    count += _check(snapshot, exact+b"\r", BAD)
    count += _check(snapshot, b" "*100000+f+b"\r\n"+g+b"\n"+b"x"*90000, BAD, GROUPED, BAD)

    # Narrow amount bounds on unsorted values must retain input order.
    indexed = dict(INDEXED, ranged=["amount"])
    amounts = [4, 11, 2, 5, 3, 4] + [80]*100
    rows = [dict(ROW, t=i, amount=x) for i, x in enumerate(amounts)]
    ranged = load_snapshot(_stream(indexed, *rows), ["filter"])
    band = dict(where=[["amount", "ge", 2], ["amount", "lt", 5]], select=["t"], limit=3)
    count += _check(ranged, _json(dict(FILTER, args=band)), [{"t": 0}, {"t": 2}, {"t": 4}])

    plain = load_snapshot(_stream(HEADER, b" "*20000+_json(ROW)), ["group"])
    count += _check(plain, f+b"\n"+g, {"error": "disabled"}, [dict(GROUPED[0], count=1, sum=8)])
    overflow = load_snapshot(_stream(HEADER, ROW, dict(ROW, amount=2**53-1)), ["group"])
    count += _check(overflow, g, {"error": "output_limit"})
    return count


if __name__ == "__main__":
    print(f"JSONL interface passed {run()} checks")
