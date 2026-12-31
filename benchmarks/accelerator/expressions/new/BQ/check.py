"""Validate the generated query and check tiny call sheets line by line."""

import operator
import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


COMPARE = {"==": operator.eq, "!=": operator.ne, "<": operator.lt,
           ">": operator.gt, "<=": operator.le, ">=": operator.ge,
           "*": lambda a, b: True}
ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def number(x):
    return type(x) is int and -1_000_000 <= x <= 1_000_000


def index(x, limit=4):
    return type(x) is int and 0 <= x < limit


def inspect_expr(node, sources, signs, depth=1):
    assert depth <= 32
    if number(node):
        return 1, 1
    assert type(node) is tuple and len(node) == 3
    op, a, b = node
    assert type(op) is str
    if op == "col":
        assert index(a) and index(b)
        sources.add(a)
        return 1, 1
    assert op in ARITH
    signs.add(op)
    left, x = inspect_expr(a, sources, signs, depth + 1)
    right, y = inspect_expr(b, sources, signs, depth + 1)
    return left + right + 1, x * y if op == "*" else x + y


def validate(seed, n):
    query = generate(seed, n)
    assert query == generate(seed, n)
    assert type(query) is tuple and len(query) == 4
    tables, edges, group, expr = query
    assert type(tables) is tuple and len(tables) == 4
    assert tuple(map(len, tables)) == (n, n, n // 2 + 1, n // 4 + 1)
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4 and all(map(number, row))
    assert type(edges) is tuple and len(edges) == 3
    for c, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        p, a, op, b = edge
        assert index(p, c) and index(a) and index(b)
        assert type(op) is str and op in COMPARE
    assert {e[2] for e in edges} == {"==", "<="}
    assert index(group) and group == 0
    sources, signs = set(), set()
    nodes, terms = inspect_expr(expr, sources, signs)
    assert sources == set(range(4)) and signs == set(ARITH)
    assert nodes <= 95 and terms == 10
    calls, leads, crews, kits = tables
    assert {r[1] for r in calls} <= {r[0] for r in leads}
    assert max(r[2] for r in calls) <= crews[0][1] <= kits[0][2]
    assert all(0 <= rebate <= delivery for delivery, rebate, _, _ in kits)
    return query


def evaluate(expr, choice):
    if type(expr) is int:
        return expr
    op, x, y = expr
    if op == "col":
        return choice[x][y]
    return ARITH[op](evaluate(x, choice), evaluate(y, choice))


def invoice(call, lead, team, kit):
    stage, craft, minimum, blocks = call
    skill, prep, lead_rate, tools = lead
    hand_rate, hands, briefing, travel = team
    delivery, credit, capacity, radio_rate = kit
    people = 1 + hands
    if skill != craft or hands < minimum or people > capacity + 1:
        return None
    # First pay for shared call time. Then price preparation and equipment.
    amount = blocks * (lead_rate + hands * hand_rate)
    amount += prep * lead_rate + briefing * hands * hand_rate
    amount += tools + travel + delivery + people * radio_rate - credit
    return stage, amount


def check_small(query):
    tables, edges, group, expr = query
    expected, actual = {}, {}
    for choice in product(*tables):
        bill = invoice(*choice)
        admitted = all(COMPARE[op](choice[p][a], choice[c][b])
                       for c, (p, a, op, b) in enumerate(edges, 1))
        assert admitted == (bill is not None)
        if admitted:
            stage, cents = bill
            key, charge = choice[0][group], evaluate(expr, choice)
            assert (key, charge) == bill and cents > 0
            count, total = expected.get(stage, (0, 0))
            expected[stage] = count + 1, total + cents
            actual.setdefault(key, []).append(charge)
    assert set(actual) == {row[0] for row in tables[0]}
    result = tuple((k, len(v), sum(v)) for k, v in sorted(actual.items()))
    assert result == tuple((s, *expected[s]) for s in sorted(expected))
    return result


def hand_check():
    # Extra workers are billed even when the call asks for just four.
    tables = (
        ((7, 2, 4, 6),),
        ((2, 1, 1600, 500), (1, 1, 1600, 500)),
        ((1100, 4, 2, 1500), (1100, 6, 2, 1500), (1100, 3, 2, 1500)),
        ((1000, 250, 4, 450), (1000, 250, 6, 450), (1000, 250, 3, 450)),
    )
    result = check_small((tables, *generate(23, 1)[1:]))
    assert result == ((7, 3, 2 * 51400 + 69900),)


if __name__ == "__main__":
    hand_check()
    for seed in (0, 1, -37, 9181):
        for n in (1, 2, 5, 8, 12):
            check_small(validate(seed, n))
    validate(579, 8192)
    print("Validated the full size and matched every small assignment.")
