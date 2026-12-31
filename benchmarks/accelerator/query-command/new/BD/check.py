"""Verify the expression and calculate film area from separate strips."""

import ast
from collections import Counter
import inspect
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import SOURCE, direct, generate


def check_source():
    assert len(SOURCE) <= 800 and all(32 <= ord(c) <= 126 for c in SOURCE)
    query = ast.parse(SOURCE, mode="eval").body
    body = ast.parse(inspect.getsource(direct)).body[0].body
    assert isinstance(body[-1], ast.Return)
    assert ast.dump(body[-1].value) == ast.dump(query)


def check_schema(data, n):
    assert type(data) is dict and set(data) == {"orders", "layouts", "films"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)


def area_from_strips(data):
    assert len(data["orders"]) <= 18
    total = 0
    for shade, side, end, tests in data["films"]:
        for style, colour, players, reserves in data["orders"]:
            if shade == colour:
                continue
            for profile, width, height, copies in data["layouts"]:
                if style != profile:
                    continue
                artwork = width * height
                borders = 2 * (side * height + end * width)
                corners = 4 * side * end
                patch = artwork + borders + corners
                total += tests * patch
                total += players * (copies * patch)
                total += reserves * (copies * patch)
    return total


def main():
    check_source()
    for seed in (-310, -1, 0, 7, 209, 2**61 + 19):
        for n in (1, 2, 3, 4, 5, 8, 10, 13, 16, 18):
            data = generate(seed, n)
            assert data == generate(seed, n)
            check_schema(data, n)
            got = direct(data)
            assert type(got) is int and got == area_from_strips(data)
            assert n == 1 or got > 0
            if n >= 16:
                orders = Counter(row[0] for row in data["orders"])
                layouts = Counter(row[0] for row in data["layouts"])
                assert any(orders[k] > 1 and layouts[k] > 1 for k in orders)

    # Each run has exactly one contrasting roll and one eligible layout.
    hand = {
        "orders": ((9, 3, 11, 1), (9, 5, 7, 0)),
        "layouts": ((9, 80, 100, 2), (5, 80, 100, 1)),
        "films": ((3, 2, 3, 1), (5, 4, 2, 2)),
    }
    assert direct(hand) == area_from_strips(hand) == 26 * 88 * 104 + 15 * 84 * 106
    check_schema(generate(117, 8192), 8192)


if __name__ == "__main__":
    main()
