"""Check shapes and compare the encoded query with a direct desk calculation."""

from itertools import product
from operator import add, eq, ge, gt, le, lt, mul, ne, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


OPS = {"+": add, "-": sub, "*": mul}
TESTS = {"==": eq, "<": lt, "<=": le, ">": gt, ">=": ge, "!=": ne}


def index(value, upper):
    assert type(value) is int and 0 <= value < upper


def expression(node, size, sources):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 1
    assert type(node) is tuple and len(node) == 3
    op, x, y = node
    assert type(op) is str
    if op == "col":
        index(x, size)
        index(y, 4)
        sources.add(x)
        return 1, 1, 1
    assert op in OPS
    a, d, p = expression(x, size, sources)
    b, e, q = expression(y, size, sources)
    return a + b + 1, 1 + max(d, e), p * q if op == "*" else p + q


def validate(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and len(data) == 4
    assert generate(seed, n) == data
    tables, edges, group, expr = data
    assert type(tables) is tuple and len(tables) == 3
    quotes, turns, trials = tables
    assert n <= len(quotes) <= 2 * n and len(turns) == len(trials) == n
    for table in tables:
        assert type(table) is tuple and len(table) <= 16384
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for i, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 4
        parent, a, op, b = edge
        index(parent, i)
        index(a, 4)
        index(b, 4)
        assert type(op) is str and (op in TESTS or op == "*")
    assert {edge[2] for edge in edges} == {"==", ">="}
    index(group, 4)
    sources = set()
    nodes, depth, terms = expression(expr, len(tables), sources)
    assert nodes <= 95 and depth <= 32 and terms <= 16
    assert sources == {0, 1, 2}

    offered = [[] for _ in turns]
    for i, (turn_id, checkout, walk, rate) in enumerate(turns):
        assert turn_id == i and checkout in range(600, 721, 15)
        assert 2 <= walk <= 10 and rate in (24, 30, 36, 42)
    for budget, turn_id, arrival, fee in quotes:
        index(turn_id, n)
        _, checkout, walk, _ = turns[turn_id]
        assert budget + checkout + walk == arrival
        assert arrival in range(720, 841, 30)
        assert fee == 1000 + ((840 - arrival) // 30) * 400
        offered[turn_id].append(arrival)
    for slots in offered:
        assert len(slots) == 1 or (len(slots) == 2 and slots[1] - slots[0] == 30)
    for clean, inspect, wait, elapsed in trials:
        assert 16 <= clean <= 42 and 3 <= inspect <= 7
        assert wait in (0, 5, 10, 15) and elapsed == clean + inspect + wait
    return data


def value(node, rows):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return rows[a][b]
    return OPS[op](value(a, rows), value(b, rows))


def exhaustive(tables, edges, group, expr):
    answer = {}
    for rows in product(*tables):
        if all(op == "*" or TESTS[op](rows[p][a], rows[i][b])
               for i, (p, a, op, b) in enumerate(edges, 1)):
            key = rows[0][group]
            count, total = answer.get(key, (0, 0))
            answer[key] = count + 1, total + value(expr, rows)
    return answer


def desk(tables, coverage):
    quotes, turns, trials = tables
    answer = {}
    for _, turn_id, arrival, _ in quotes:
        _, checkout, walk, rate = turns[turn_id]
        price = 2600 - ((arrival - 720) // 30) * 400
        for clean, inspect, wait, _ in trials:
            ready = checkout + walk + clean + wait + inspect
            if ready > arrival:
                coverage.add("late")
                continue
            if ready == arrival:
                coverage.add("exact")
            charge = rate * (ready - checkout - wait)
            coverage.add("loss" if charge > price else "covered")
            count, total = answer.get(arrival, (0, 0))
            answer[arrival] = count + 1, total + price - charge
    return answer


def main():
    coverage = set()
    for seed in range(-3, 29):
        for n in (1, 2, 5, 9):
            data = validate(seed, n)
            assert exhaustive(*data) == desk(data[0], coverage), (seed, n)
    assert coverage == {"late", "exact", "loss", "covered"}, coverage
    assert generate(0, 5) != generate(1, 5)
    validate(908, 8192)
    print("All application checks passed")


if __name__ == "__main__":
    main()
