"""Check the query against loads packed separately for each itinerary."""

import ast
from collections import Counter, defaultdict
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_expression():
    assert type(SOURCE) is str and len(SOURCE) <= 800
    assert all(32 <= ord(c) < 127 for c in SOURCE)
    tree = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    func, = (node for node in tree.body
             if isinstance(node, ast.FunctionDef) and node.name == "direct")
    actual, = (node.value for node in ast.walk(func) if isinstance(node, ast.Return))
    expression = ast.parse(SOURCE, mode="eval").body
    assert ast.dump(expression) == ast.dump(actual)
    assert len(expression.args[0].generators) == 3


def schema(data, n):
    assert type(data) is dict and set(data) == {"bookings", "contents", "routes"}
    for rows in data.values():
        assert type(rows) is tuple and len(rows) == n
        sample = rows if n <= 32 else (rows[0], rows[n // 2], rows[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)


def packed_freight(data):
    # Expand the packing list into individual pieces plus one wrapper per line.
    pieces = defaultdict(list)
    for design, units, grams, wrapper in data["contents"]:
        pieces[design].extend([grams] * units)
        pieces[design].append(wrapper)

    loads = Counter()
    for design, itinerary, ordered, spare in data["bookings"]:
        for quantity in (ordered, spare):
            for _ in range(quantity):
                loads[itinerary] += sum(pieces[design])

    deliveries = 0
    collections = 0
    for itinerary, _, outward, inward in data["routes"]:
        deliveries += loads[itinerary] * outward
        collections += loads[itinerary] * inward
    return deliveries + collections


def main():
    check_expression()
    # Three kits, each with two 50 g pieces in a 5 g wrap, moving 10 km.
    example = {"bookings": ((13, 7, 2, 1),), "contents": ((13, 2, 50, 5),),
               "routes": ((7, 0, 6, 4),)}
    assert direct(example) == packed_freight(example) == 3150

    for seed in (-37, 0, 1, 2, 19, 144, 67250):
        for n in (1, 2, 3, 4, 5, 7, 8, 11, 16, 21):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer == packed_freight(data) and answer > 0
            if n >= 16:
                for idx, name in enumerate(("contents", "routes")):
                    orders = Counter(line[idx] for line in data["bookings"])
                    details = Counter(line[0] for line in data[name])
                    assert orders.keys() == details.keys()
                    assert any(orders[k] > 1 and details[k] > 1 for k in orders)
    assert generate(2, 8) != generate(3, 8)
    for n in (100, 1024, 8192):
        schema(generate(453, n), n)


if __name__ == "__main__":
    main()
