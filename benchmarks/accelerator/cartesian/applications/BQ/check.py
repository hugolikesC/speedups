"""Check the expression against itemized invoices on small inputs."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def shape(expr, fields):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 1
    assert type(expr) is tuple and len(expr) == 3
    op, a, b = expr
    assert type(op) is str
    if op == "col":
        assert type(a) is int and type(b) is int and 0 <= a < 4 and 0 <= b < 4
        fields.add((a, b))
        return 1, 1, 1
    assert op in ("+", "-", "*")
    na, da, ta = shape(a, fields)
    nb, db, tb = shape(b, fields)
    terms = ta * tb if op == "*" else ta + tb
    return 1 + na + nb, 1 + max(da, db), terms


def interpret(expr, rows):
    if type(expr) is int:
        return expr
    op, a, b = expr
    if op == "col":
        return rows[a][b]
    x, y = interpret(a, rows), interpret(b, rows)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def invoice(reservation, inventory, supplier, carrier):
    kits, days, stops, km = reservation
    ready, standby, daily, prep = inventory
    first, extra, inspection, inbound = supplier
    dispatch, per_km, per_stop, per_kit = carrier
    total = inbound
    for kit in range(kits):
        if kit < ready + standby:
            if kit >= ready:
                total += prep
            total += daily * days
        else:
            total += inspection
            for day in range(days):
                total += first if day == 0 else extra
    for _ in range(2):
        total += dispatch + km * per_km + stops * per_stop + kits * per_kit
    return total


def validate(seed, n):
    batch = generate(seed, n)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == generate(seed, n)
    tables, expr = batch
    assert type(tables) is tuple and len(tables) == 4
    for table, scale in zip(tables, (1, 4, 16, 8)):
        assert type(table) is tuple and len(table) == 1 + (n - 1) // scale
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1_000_000 <= x <= 1_000_000 for x in row)
    assert all(kits >= 16 and kits % 4 == 0 and min(days, stops, km) > 0
               for kits, days, stops, km in tables[0])
    assert all(0 <= ready <= ready + standby <= 12 for ready, standby, _, _ in tables[1])
    assert all(0 < extra < first for first, extra, _, _ in tables[2])
    fields = set()
    nodes, depth, terms = shape(expr, fields)
    assert nodes <= 127 and depth <= 32 and 1 <= terms <= 64
    assert len(fields) == 16
    return tables, expr


if __name__ == "__main__":
    for seed in (0, 17, 64):
        for n in (1, 4, 9, 17):
            tables, expr = validate(seed, n)
            for selection in product(*tables):
                assert interpret(expr, selection) == invoice(*selection)
        validate(seed, 8192)
    for invalid in (0, -1, 8193, True):
        try:
            generate(0, invalid)
        except ValueError:
            continue
        raise AssertionError(invalid)
    print("Shape, determinism, size limits and itemized invoices checked.")
