"""Check the query contract and replay the booking rules on small inputs."""

from itertools import product
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}
PREDICATES = {"==": operator.eq, ">=": operator.ge}


def integer(x, low=-1_000_000, high=1_000_000):
    assert type(x) is int and low <= x <= high


def shape(expr):
    if type(expr) is int:
        integer(expr)
        return 1, 1, 1, set()
    assert type(expr) is tuple and len(expr) == 3
    op, x, y = expr
    assert type(op) is str
    if op == "col":
        integer(x, 0, 2)
        integer(y, 0, 3)
        return 1, 1, 1, {x}
    assert op in OPS
    ln, ld, lt, ls = shape(x)
    rn, rd, rt, rs = shape(y)
    terms = lt * rt if op == "*" else lt + rt
    return ln + rn + 1, max(ld, rd) + 1, terms, ls | rs


def validate(payload, n):
    assert type(payload) is tuple and len(payload) == 4
    tables, edges, group, expr = payload
    assert type(tables) is tuple and len(tables) == 3
    for table in tables:
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            for field in row:
                integer(field)
    openings, lessons, quotes = tables
    for i, (slot, hour, length, wall) in enumerate(openings):
        assert slot == i and 8 <= hour <= 20
        assert 2 <= length <= 8 and 4 * hour + length <= 4 * 22
        assert wall > 0
    for length, size, price, shoes in lessons:
        assert 2 <= length <= 8 and 0 <= shoes <= size and 1 <= size <= 4
        assert price > 0
    for i, (offer, slot, rate, fixed) in enumerate(quotes):
        assert offer == i and 0 <= slot < n and rate > 0 and fixed >= 0
    integer(group, 0, 3)
    assert group == 1
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        integer(parent, 0, child - 1)
        integer(a, 0, 3)
        integer(b, 0, 3)
        assert type(op) is str and op in PREDICATES
    assert {e[2] for e in edges} == {">=", "=="}
    nodes, depth, terms, sources = shape(expr)
    assert nodes <= 95 and depth <= 32 and terms <= 16
    assert sources == {0, 1, 2}


def evaluate(expr, rows):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return rows[x][y]
    return OPS[op](evaluate(x, rows), evaluate(y, rows))


def enumerate_query(tables, edges, group, expr):
    """Interpret the supplied syntax directly over physical row triples."""
    counts, totals = {}, {}
    for rows in product(*tables):
        if all(PREDICATES[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            hour = rows[0][group]
            counts[hour] = counts.get(hour, 0) + 1
            totals[hour] = totals.get(hour, 0) + evaluate(expr, rows)
    return tuple((h, counts[h], totals[h]) for h in sorted(counts))


def replay(tables):
    """Follow each instructor offer to its opening and bill each lesson."""
    openings, lessons, quotes = tables
    by_slot = {slot: (hour, length * 15, wall)
               for slot, hour, length, wall in openings}
    margins = {}
    for _, slot, coach, fixed in quotes:
        hour, minutes, wall = by_slot[slot]
        for length, guests, fee, shoes in lessons:
            if length * 15 > minutes:
                continue
            bill = (guests - shoes) * fee + shoes * (fee + 400)
            bill -= fixed
            for _ in range(length):
                bill -= coach
                bill -= wall
            margins.setdefault(hour, []).append(bill)
    return tuple((h, len(m), sum(m)) for h, m in sorted(margins.items()))


def main():
    for n in (1, 2, 4, 9, 13, 8192):
        for seed in (0, 1, 81, -13):
            payload = generate(seed, n)
            validate(payload, n)
            assert payload == generate(seed, n)
            if n <= 13:
                assert enumerate_query(*payload) == replay(payload[0]), (seed, n)

    # The last opening has two quotes. The third opening has none.
    assert enumerate_query(*generate(1, 4)) == (
        (11, 2, 4200), (17, 2, -500), (18, 1, -750)
    )
    assert enumerate_query(*generate(0, 1)) == ()
    assert enumerate_query(*generate(81, 1)) == ((12, 1, 1850),)

    # Replaying both copies yields two gains and two losses of 225 cents.
    duplicate_bookings = (
        ((0, 18, 3, 225), (1, 9, 3, 125)),
        ((3, 1, 2900, 1),) * 2,
        ((0, 0, 800, 0), (1, 0, 950, 0)),
    )
    example = (duplicate_bookings, *generate(1, 2)[1:])
    validate(example, 2)
    assert enumerate_query(*example) == replay(duplicate_bookings) == ((18, 4, 0),)
    print("Contract, determinism, booking replay and large generation passed.")


if __name__ == "__main__":
    main()
