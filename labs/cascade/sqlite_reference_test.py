"""Compare all six optional SQLite queries with direct input-order scans."""
import random

if __package__:
    from .sqlite_reference import SqlReference
else:
    from sqlite_reference import SqlReference


def _scan(rows, name, args):
    if name == "counts":
        active, first, second, lo, hi = args
        return sum(1 for row in rows if row["active"] == active
                   and row["region"] not in (first, second) and lo <= row["t"] < hi)
    if name == "totals":
        start, stop = args
        grouped = {}
        for row in rows:
            if start <= row["t"] < stop:
                grouped.setdefault(row["region"], []).append(row["amount"])
        return [{"key": region, "count": len(amounts), "sum": sum(amounts)}
                for region, amounts in grouped.items()]

    result = []
    for row in rows:
        if not row["active"]:
            continue
        if name == "interval":
            if args[0] <= row["t"] < args[1]:
                result.append({"account": row["account"], "amount": row["amount"]})
        elif name == "band":
            if args[0] <= row["amount"] < args[1]:
                result.append({"t": row["t"], "amount": row["amount"]})
        elif name == "early" or row["account"] == args[0]:
            if row["amount"] >= args[-1]:
                result.append({"t": row["t"], "amount": row["amount"]})
    return result[:12 if name == "interval" else 8]


def _check(rows, queries):
    db = SqlReference(rows)
    try:
        for name, args in queries:
            wanted = _scan(rows, name, args)
            actual = getattr(db, name)(args)
            if type(actual) is not type(wanted) or actual != wanted:
                raise AssertionError(f"{name}{args} expected {wanted!r}, got {actual!r}")
            if isinstance(actual, list) and actual:
                actual[0].clear()
    finally:
        db.close()
    return len(queries)


def run():
    # Repeated t, inactive rows, ties at the cap, and a region whose first
    # appearance inside an interval differs from its first global appearance.
    rows = [dict(t=i//17, account=i % 2, region=("z", "a", "é", "O'Brien")[i % 4],
                 active=i % 5 != 0, amount=i-23) for i in range(68)]
    fixed = [("lookup", (0, -23)), ("lookup", (0, 5)), ("lookup", (99, -100)),
             ("early", (-23,)), ("early", (44,)), ("early", (45,))]
    fixed += [(name, window) for name in ("interval", "totals")
              for window in ((-1, 5), (0, 1), (1, 3), (3, 4), (2, 2), (3, 2))]
    fixed += [("band", bounds) for bounds in ((-100, 100), (-22, -18), (5, 5), (10, 1))]
    fixed += [("counts", args) for args in (
        (True, "z", "a", 1, 3), (False, "a", "a", 0, 4),
        (False, "missing", "é", 0, 1), (True, "a", "z", 3, 2))]
    count = sum(_check(data, fixed) for data in ([], rows[:1], rows))

    rng = random.Random(48102)
    rows = [dict(t=i//3, account=rng.randrange(1500), region=f"r{rng.randrange(24)}",
                 active=rng.random() < .75, amount=rng.randint(-10000, 10000))
            for i in range(12000)]
    queries = []
    for _ in range(16):
        start = rng.randrange(3967)
        span = rng.randint(2000, 3600)
        left = rng.randrange(4001-span)
        minimum = rng.randint(-10000, 10000)
        queries.extend([("lookup", (rng.randrange(1500), minimum)),
                        ("interval", (start, start+33)), ("totals", (left, left+span)),
                        ("early", (minimum,))])
    for lo in [rng.randint(-10000, 9989) for _ in range(16)]:
        queries.append(("band", (lo, lo+12)))
    queries.extend([("band", (-9000, 9000)), ("band", (-30, 30))])
    queries.extend(("counts", (bool(i % 2), "r0", f"r{i}", i*100, 3800)) for i in range(16))
    # Re-execute after callers have mutated the earlier result objects.
    return count + _check(rows, queries+queries[:4])


if __name__ == "__main__":
    print(f"SQLite reference passed {run()} direct scan comparisons")
