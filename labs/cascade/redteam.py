"""Independent conformance checks for typed filtering and grouping.

The public snapshot, compiled plan and JSON entry points are checked against
a simple full scan of every row, without using Cascade's parser,
indexes, output helpers or validation code. Invalid inputs have explicit
decline expectations. Run with Python 3.10+ and -B. No data files required.
"""
import json
import random
from collections import Counter
from copy import deepcopy

if __package__:
    from .cascade import Cascade
else:
    from cascade import Cascade


DATASET = "sales.v1"
SCHEMA = {"id": int, "team": str, "ok": bool}
TOOLS = ("filter", "group")
MAX_INT = 2**53 - 1
SEED = 0xCA5CADE


def _wire(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def _size(data):
    return len(_wire(data).encode("utf-8"))


def _request(tool="filter", **args):
    if not args:
        if tool == "filter":
            args = dict(where=[], select=["id", "ok"], limit=10)
        else:
            args = dict(where=[], group_by="team", sum_field="id")
    return dict(protocol="cascade.v1", tool=tool, dataset=DATASET, args=args)


def _row(i, team="east", ok=True):
    return dict(id=i, team=team, ok=ok)


def _match(row, clause):
    field, op, value = clause
    current = row[field]
    if type(value) is not type(current):
        raise AssertionError("ill-typed oracle input")
    if op == "eq":
        return current == value
    if op == "ne":
        return current != value
    if type(current) is not int:
        raise AssertionError("ill-typed comparison")
    return {"lt": current < value, "le": current <= value,
            "gt": current > value, "ge": current >= value}[op]


def oracle(rows, request):
    """Expected result for well-typed input, including output limit checks."""
    args = request["args"]
    matches = [row for row in rows if all(_match(row, c) for c in args["where"])]
    if request["tool"] == "filter":
        result = [{k: row[k] for k in args["select"]} for row in matches[:args["limit"]]]
    else:
        by, field = args["group_by"], args["sum_field"]
        # Use a list of keys and a fresh scan per group. A shared index or
        # a shared running-sum implementation could mask ordering mistakes.
        keys = []
        for row in matches:
            if row[by] not in keys:
                keys.append(row[by])
                if len(keys) > 256:
                    return None
        result = []
        for key in keys:
            members = [row for row in matches if row[by] == key]
            entry = {"key": key, "count": len(members)}
            if field is not None:
                total = sum(row[field] for row in members)
                if abs(total) > MAX_INT:
                    return None
                entry["sum"] = total
            result.append(entry)
    return result if _size(result) <= 65536 else None


def _same(actual, expected):
    if expected is None:
        return actual is None
    if type(actual) is not list or len(actual) != len(expected):
        return False
    for got, want in zip(actual, expected):
        if type(got) is not dict or list(got) != list(want):
            return False
        for k, v in want.items():
            if type(got[k]) is not type(v) or got[k] != v:
                return False
    return True


def _router(rows, **kwargs):
    params = dict(dataset=DATASET, schema=SCHEMA.copy(), rows=rows,
                  indexed=("id",), enabled=TOOLS)
    params.update(kwargs)
    return Cascade(**params)


class Checks:
    def __init__(self):
        self.count = Counter()

    def compare(self, router, raw, expected, label, **mode):
        try:
            result = router.try_local(raw, **mode)
        except Exception as exc:
            raise AssertionError(f"{label} raised {type(exc).__name__} on {repr(raw)[:250]}") from exc
        if not _same(result, expected):
            raise AssertionError(f"{label} failed on {repr(raw)[:250]} "
                                 f"expected {repr(expected)[:180]} got {repr(result)[:180]}")
        self.count[label] += 1
        return result

    def query(self, router, data, expected, label):
        raw = data if isinstance(data, str) else _wire(data)
        return self.compare(router, raw, expected, label, trusted=True)

    def decline(self, router, data, label="malformed"):
        self.query(router, data, None, label)
        if isinstance(data, dict):
            self.bad_plan(router, data)

    def bad_plan(self, snapshot, query):
        try:
            snapshot.prepare(query)
        except ValueError:
            self.count["invalid_plan"] += 1
        else:
            raise AssertionError(f"compiled invalid query {repr(query)[:180]}")

    def plan(self, snapshot, query, expected):
        # The caller can discard or reuse both its input and the last output.
        payload = deepcopy(query)
        prepared = snapshot.prepare(payload)
        args = payload["args"]
        for clause in args["where"]:
            clause[:] = ["missing", "eq", None]
        args["where"].clear()
        if "select" in args:
            args["select"][:] = ["missing"]
            args["limit"] = 0
        else:
            args["group_by"] = args["sum_field"] = "missing"
        args.clear()
        payload.clear()
        for _ in range(2):
            try:
                actual = prepared.execute()
            except ValueError:
                if expected is not None:
                    raise
                self.count["plan_limit"] += 1
                continue
            if expected is None or not _same(actual, expected):
                raise AssertionError(f"wrong plan result on {repr(query)[:150]} "
                                     f"expected {repr(expected)[:150]} got {repr(actual)[:150]}")
            self.count["execute"] += 1
            if actual:
                actual[0].clear()
            actual[:] = [{"discarded": 0}]

    def both(self, snapshot, rows, request, label):
        expected = oracle(rows, request)
        self.query(snapshot, request, expected, label)
        self.plan(snapshot, request, expected)

    def invalid_setup(self, **overrides):
        config = dict(dataset=DATASET, schema=SCHEMA.copy(), rows=[_row(1)],
                      indexed=["id"], enabled=list(TOOLS))
        config.update(overrides)
        try:
            Cascade(**config)
        except (ValueError, TypeError):
            self.count["invalid_setup"] += 1
        else:
            raise AssertionError(f"accepted invalid setup {repr(overrides)[:180]}")


def _differential(check, trials):
    rng = random.Random(SEED)
    names = ("", "east", "East", "é", "e\u0301", "海", "🌍", "a\nb",
             " ", "\x00", 'a"b', "\\", "west", "Σ")
    rows = [_row(rng.randint(-9, 9), rng.choice(names), bool(rng.getrandbits(1)))
            for _ in range(79)]
    rows.extend([rows[1].copy(), rows[2].copy(), rows[1].copy()])
    routers = [_router((r.copy() for r in rows), indexed=index)
               for index in [(), ("id",), ["team", "ok", "id"]]]
    ordered = sorted(rows, key=lambda row: row["id"])
    windows = [(k, field) for k in SCHEMA for field in (None, "id")]
    fast = _router(ordered, indexed=["team", "ok"], monotone=["id"], windows=windows)
    for i in range(trials):
        anchor = rng.choice(rows)
        clauses = []
        for _ in range(rng.choice((0, 1, 1, 2, 3, 5, 16))):
            k = rng.choice(("id", "id", "team", "ok"))
            ops = ["eq", "ne"] if k != "id" else ["eq", "ne", "gt", "ge", "lt", "le"]
            value = (anchor if rng.random() < .7 else rng.choice(rows))[k]
            clauses.append([k, rng.choice(ops), value])
        if i % 2:
            cols = rng.sample(list(SCHEMA), rng.randint(1, len(SCHEMA)))
            data = _request(where=clauses, select=cols, limit=rng.choice([0, 1, 4, 35, 256]))
        else:
            data = _request("group", where=clauses, group_by=rng.choice(list(SCHEMA)),
                            sum_field=rng.choice([None, "id"]))
        expected = oracle(rows, data)
        raw = " \r\n" + json.dumps(data, sort_keys=bool(i & 2), ensure_ascii=bool(i & 4)) + "\t"
        for router in routers:
            check.query(router, raw, expected, "differential")
            check.plan(router, data, expected)
        check.both(fast, ordered, data, "window")


def _modes(check):
    rows = [_row(3), _row(2, "west", False), _row(3, "west"), _row(3)]
    configured = _router(rows)
    disabled = Cascade(dataset=DATASET, schema=SCHEMA, rows=rows)
    for tool in TOOLS:
        data = _request(tool)
        raw = _wire(data)
        expected = oracle(rows, data)
        check.compare(configured, raw, None, "gating")
        for untrusted in (False, None, 1, "true", [True]):
            check.compare(configured, raw, None, "gating", trusted=untrusted)
        check.decline(disabled, data, "gating")
        for allowed in TOOLS:
            router = _router(rows, enabled=[allowed])
            if tool == allowed:
                check.query(router, raw, expected, "gating")
            else:
                check.decline(router, data, "gating")
        check.both(_router([]), [], data, "empty")
        # Returned values must be fresh and must not alias the stored rows.
        first = check.query(configured, raw, expected, "repeat")
        first[0].clear()
        first.clear()
        check.query(configured, raw, expected, "repeat")
    if rows[0] != _row(3):
        raise AssertionError("mutated input rows")
    for where in ([["id", "eq", 3], ["id", "eq", 3]],
                  [["id", "eq", 3], ["id", "eq", 2]],
                  [["id", "eq", 3], ["ok", "eq", True], ["team", "ne", "east"]]):
        data = _request(where=where, select=["team", "ok", "id"], limit=256)
        check.both(configured, rows, data, "intersection")


def _reject(check):
    router = _router([_row(1, "east"), _row(2, "west", False)])
    good = _wire(_request())
    for value in (None, 1, True, [], _request(), good.encode(), bytearray(good.encode())):
        check.compare(router, value, None, "wire_type", trusted=True)
    for raw in ("", " ", "total sales by team", "use filter id = 1", "Please run " + good,
                "either " + good + " or group by team", "json\n" + good,
                "```json\n" + good + "\n```", "[]", "{}", "null", "false", "1",
                '"filter"', json.dumps(good), "[" + good + "]", good[:-1],
                good + " " + good, good + ".", good + " // ok", "\ufeff" + good,
                good + "\x00", good[:-1] + ",}", "["*1200 + "]"*1200):
        check.decline(router, raw)
    for tool in TOOLS:
        req = _request(tool)
        for key in req:
            check.decline(router, {k: v for k, v in req.items() if k != key})
        check.decline(router, dict(req, note="natural language"))
        for key in req["args"]:
            reduced = {k: v for k, v in req["args"].items() if k != key}
            check.decline(router, dict(req, args=reduced))
        check.decline(router, dict(req, args=dict(req["args"], extra=True)))
        for obj in (req, req["args"]):
            for key, val in obj.items():
                # Duplicate identical members and escaped spellings collide
                # after JSON decoding, even when last-value-wins looks valid.
                member = _wire(key) + ":" + _wire(val)
                escaped = '"\\u%04x%s"' % (ord(key[0]), key[1:])
                for before in (member, escaped + ":null"):
                    raw = _wire(req).replace(member, before + "," + member, 1)
                    check.decline(router, raw, "duplicate")
    for k, values in {
        "dataset": ("Sales.v1", "sales", "sales.v1 ", "", None, 1, [], {}),
        "protocol": ("cascade", "cascade.v2", "CASCADE.V1", None, True, [], {}),
        "tool": ("Filter", "filter ", "group_by", "sum", "filter or group", [], {}, None),
        "args": (None, True, "id", [], [1]),
    }.items():
        for v in values:
            check.decline(router, dict(_request(), **{k: v}))
    for tool, key, values in (
        ("filter", "limit", [-1, 257, None, True, 1.0, "1", {}, []]),
        ("filter", "select", [[], ["id", "id"], ["ID"], ["id", None], ["ok", []],
                              [["id"]], "id", None, {}, 1]),
        ("group", "sum_field", ["ok", "team", "", "missing", False, {}, []]),
        ("group", "group_by", ["", "Team", "bad", None, True, {}, []]),
    ):
        for value in values:
            req = _request(tool)
            req["args"][key] = value
            check.decline(router, req)
    for token in ("-0", "-0.0", "0.0", "1e0", "NaN", "Infinity", "-Infinity",
                  "+1", "01", "9"*5000):
        check.decline(router, good.replace('"limit":10', '"limit":'+token))
        raw = _wire(_request(where=[["id", "eq", 7]], select=["id"], limit=0))
        check.decline(router, raw.replace(',"eq",7', ',"eq",'+token))
    bad_clauses = [[], {}, None, 0, "id=1", ["id"], ["id", "eq"], ["id", "eq", 1, 2],
                   ["id", "EQ", 1], ["id", "=", 1], ["id", "unknown", 1],
                   ["bad", "eq", 1], [None, "eq", True], [[], "ne", 0],
                   ["id", [], 1], ["id", {}, 2], ["team", "le", "east"], ["ok", "lt", False]]
    for field, invalid in {
        "id": [None, True, False, "1", 1.0, [], {}, MAX_INT+1, -MAX_INT-1],
        "team": [None, True, 0, [], {}, "x"*513],
        "ok": [None, 0, 1, "false", {}, []],
    }.items():
        bad_clauses.extend([field, op, v] for v in invalid for op in ("eq", "ne"))
    for tool in TOOLS:
        for bad in [None, True, {}, "ok", ["id", "eq", 1], [["id", "eq", 1]]*17]:
            req = _request(tool)
            req["args"]["where"] = bad
            check.decline(router, req)
        for clause in bad_clauses:
            req = _request(tool)
            req["args"]["where"] = [clause]
            check.decline(router, req)
            # Validation must finish even when the index finds no rows.
            req["args"]["where"] = [["id", "eq", 888], clause]
            if tool == "filter":
                req["args"]["limit"] = 0
            check.decline(router, req)
    for s in ("\ud800", "\udfff", "x\ud800y"):
        req = _request(where=[["team", "eq", s]], select=["id"], limit=1)
        check.decline(router, json.dumps(req))
        check.decline(router, _wire(req))


class _Text(str):
    pass


class _Record(dict):
    pass


def _configuration(check):
    for dataset in ("", ".x", "4", "-t", "_name", "a b", "a\n", "é", "s"*65, 5, None):
        check.invalid_setup(dataset=dataset)
    for schema in ({}, {"x": float}, {"x": object}, {"id": None}, {"": str},
                   {"a.b": int}, {"9": bool}, {"A\n": int}, {"é": int},
                   {"k"*65: int},
                   {"f"+str(i): int for i in range(33)}):
        check.invalid_setup(schema=schema, rows=[], indexed=[])
    check.invalid_setup(rows=[_row(1), _row(0)], monotone=["id"])
    check.invalid_setup(monotone=["team"])
    check.invalid_setup(windows=[("team", "ok")])
    check.invalid_setup(windows=[("team", "id")]*2)
    for bad in (None, [], _Record(_row(0)), {}, {"id": 1}, dict(_row(1), other=1),
                _row(True), _row(1.5), _row(None), _row(MAX_INT+1), _row(-MAX_INT-1),
                _row(1, "x"*513), _row(1, "\ud800"), _row(1, _Text("x")), _row(1, "A", 0)):
        check.invalid_setup(rows=[bad])
    for names in ("id", {"id"}, ["unknown"], ["id", "id"], [0], [None], [[]]):
        check.invalid_setup(indexed=names)
    for names in ("filter", {"filter"}, ["other"], ["filter", "filter"], [0], [None], [[]]):
        check.invalid_setup(enabled=names)

    # Largest valid identifiers, 32 projections and a 16-way conjunction.
    dataset = "X_.-" + "x"*60
    schema = {"_"+"Z"*63: int, **{"k"+str(i): int for i in range(31)}}
    rows = [{name: i for i, name in enumerate(schema)}]
    snapshot = Cascade(dataset=dataset, schema=schema, rows=rows, enabled=["filter"])
    req = _request(where=[["k0", "eq", 1]]*16, select=list(reversed(schema)), limit=256)
    req["dataset"] = dataset
    check.both(snapshot, rows, req, "schema_limit")


def _typed_reject(check):
    snapshot = _router([_row(1)])
    for bad in (None, [], True, "filter", _Record(_request())):
        check.bad_plan(snapshot, bad)
    for key, value in (("where", ()), ("where", [("id", "eq", 1)]),
                       ("where", [["id", "eq", 2**53]]),
                       ("where", [["team", "eq", _Text("east")]]),
                       ("where", [["team", "eq", "\udfff"]]),
                       ("where", [["id", "eq", float("nan")]]),
                       ("where", [["id", "lt", float("inf")]]),
                       ("select", ("id",)), ("select", [_Text("id")])):
        req = _request()
        req["args"][key] = value
        check.bad_plan(snapshot, req)
    for field, key in (("protocol", "cascade.v1"), ("tool", "filter"), ("dataset", DATASET)):
        req = _request()
        req[field] = _Text(key)
        check.bad_plan(snapshot, req)
    for key in ("protocol", "dataset", "args", "tool"):
        req = _request()
        req[_Text(key)] = req.pop(key)
        check.bad_plan(snapshot, req)


def _snapshot_reuse(check):
    rows = [_row(4, "z"), _row(-1, "b"), _row(4, "a", False),
            _row(4, "z", False), _row(-2, "b"), _row(-1, "a")]
    originals = deepcopy(rows)
    indexed = ["id", "ok"]
    schema, enabled = SCHEMA.copy(), list(TOOLS)
    snapshot = _router(rows, schema=schema, indexed=indexed, enabled=enabled)
    pairs = [
        _request(where=[["id", "eq", 4]], select=["team", "ok"], limit=2),
        _request("group", where=[["id", "ge", -2]], group_by="team", sum_field="id"),
        _request("group", where=[["ok", "ne", False]], group_by="id", sum_field=None),
    ]
    plans = [snapshot.prepare(deepcopy(req)) for req in pairs]
    for obj in [*rows, rows, indexed, schema, enabled]:
        obj.clear()
    for req in pairs:
        check.both(snapshot, originals, req, "snapshot")
    for j in (0, 1, 2, 2, 1, 0):
        actual = plans[j].execute()
        if not _same(actual, oracle(originals, pairs[j])):
            raise AssertionError("interleaved plan execution changed a result")
        for entry in actual:
            entry.clear()
        check.count["interleaved"] += 1


def _boundary(check):
    rows = [_row(MAX_INT, "é"), _row(-MAX_INT, "e\u0301"), _row(1, "🌍"*512),
            _row(-1, "east"), _row(0, ""), _row(-2, "east")]
    snapshot = _router(rows, indexed=("id", "team"))
    for row in rows:
        for key in ("id", "team"):
            data = _request(where=[[key, "eq", row[key]]], select=["id", "team"], limit=256)
            check.both(snapshot, rows, data, "scalar_limit")
            check.query(snapshot, json.dumps(data), oracle(rows, data), "escaped")
    req = _request(where=[["team", "eq", "é"]], select=["id"], limit=256)
    wire = _wire(req)
    for count in (16383, 16384, 16385):
        raw = wire + " "*(count-len(wire.encode("utf-8")))
        expected = oracle(rows, req) if count <= 16384 else None
        check.query(snapshot, raw, expected, "raw_bytes")
    # The typed interface has the same value limits but no wire byte cap.
    big = _request(where=[["team", "eq", "🌍"*512]]*16, select=["id"], limit=1)
    check.decline(snapshot, _wire(big), "raw_bytes")
    check.plan(snapshot, big, oracle(rows, big))
    for sign in (-1, 1):
        for tail in ([], [sign], [sign, -sign]):
            rows = [_row(sign*MAX_INT)] + [_row(value) for value in tail]
            check.both(_router(rows), rows, _request("group"), "sum_limit")
    for width in (255, 256, 257):
        rows = [_row(i, f"k{i}") for i in range(width)]
        snapshot = _router(rows, monotone=["id"], windows=[("team", "id")])
        for data in (_request("group"), _request(where=[], select=["id"], limit=256)):
            check.both(snapshot, rows, data, "cardinality")

    # Set the compact result length in bytes, including keys and punctuation.
    # A non-BMP scalar occupies four UTF-8 bytes and one Python character.
    for tool in TOOLS:
        req = (_request("group") if tool == "group"
               else _request(where=[], select=["team"], limit=256))
        for size in (65535, 65536, 65537):
            rows = [_row(i, str(i)) for i in range(40)]
            extra = size - _size(oracle(rows, req))
            for j, row in enumerate(rows):
                n = extra//len(rows) + int(j < extra % len(rows))
                row["team"] += "🌍"*(n//4) + "x"*(n % 4)
            # Check actual payload bytes independently of the oracle cap.
            shape = [({"key": r["team"], "count": 1, "sum": r["id"]}
                      if tool == "group" else {"team": r["team"]}) for r in rows]
            if _size(shape) != size:
                raise AssertionError("bad byte boundary fixture")
            check.both(_router(rows), rows, req, "output_bytes")


def run(trials=180):
    """Run deterministic checks and return counts of successful comparisons."""
    checks = Checks()
    _configuration(checks)
    _modes(checks)
    _reject(checks)
    _typed_reject(checks)
    _snapshot_reuse(checks)
    _boundary(checks)
    _differential(checks, trials)
    return dict(sorted(checks.count.items()))


if __name__ == "__main__":
    counts = run()
    print("Seed", SEED, "checks", sum(counts.values()))
    print(_wire(counts))
