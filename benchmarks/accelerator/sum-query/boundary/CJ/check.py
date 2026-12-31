"""Check the expression and independently account for each scheduled show."""

import ast
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def check_source():
    text = workload.SOURCE
    assert text.isascii() and text.isprintable() and len(text) <= 800
    parsed = ast.parse(text)
    assert len(parsed.body) == 1 and isinstance(parsed.body[0], ast.Expr)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    direct, = (node for node in module.body
               if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result, = (node for node in direct.body if isinstance(node, ast.Return))
    assert ast.dump(parsed.body[0].value) == ast.dump(result.value)
    query = result.value.args[0]
    assert tuple(g.iter.id for g in query.generators) == ("bookings", "spots", "sections")
    assert isinstance(query.generators[1].ifs[0].ops[0], ast.Eq)
    assert isinstance(query.generators[2].ifs[0].ops[0], ast.NotEq)


def schema(data, n):
    assert type(data) is dict and set(data) == {"bookings", "spots", "sections"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for i, row in enumerate(table, 1):
            assert type(row) is tuple and len(row) == 4 and row[3] == i
            assert all(type(x) is int and -1000000 <= x <= 1000000 for x in row)
    assert all(0 <= gap < span for _, span, gap, _ in data["sections"])
    assert all(0 < plays <= 3 and seconds > 0 for _, seconds, plays, _ in data["spots"])
    assert all(1 <= nights <= 3 for _, _, nights, _ in data["bookings"])


def schedule_total(data):
    # Reconstruct reel durations one showing at a time. Subtract the
    # covered bank from the whole display before charging each night.
    duration = Counter()
    for reel, seconds, plays, _ in data["spots"]:
        for _ in range(plays):
            duration[reel] += seconds
    lengths = Counter()
    for bank, span, gap, _ in data["sections"]:
        lengths[bank] += span
        lengths[bank] -= gap
    full = sum(lengths.values())
    total = 0
    for reel, hidden, nights, _ in data["bookings"]:
        for _ in range(nights):
            total += duration[reel] * (full - lengths[hidden])
    return total


def check():
    check_source()
    hand = {
        "bookings": ((10, 1, 2, 1), (10, 2, 1, 2), (20, 2, 3, 3)),
        "spots": ((10, 10, 2, 1), (10, 15, 1, 2), (20, 30, 1, 3)),
        "sections": ((1, 300, 20, 1), (2, 250, 10, 2), (1, 150, 10, 3)),
    }
    # The two banks provide 420 and 240 cm, the two reels 35 and 30 s.
    assert workload.direct(hand) == schedule_total(hand) == 69300
    for seed in (-12, 0, 1, 2, 7, 111, 5001, 923456):
        for n in (1, 2, 3, 6, 8, 9, 12, 15, 16, 17, 24, 31):
            data = workload.generate(seed, n)
            schema(data, n)
            assert data == workload.generate(seed, n)
            got = workload.direct(data)
            assert type(got) is int and got == schedule_total(data)
            assert (got > 0) == (n > 1)
            if n >= 16:
                booked = Counter(row[0] for row in data["bookings"])
                spots = Counter(row[0] for row in data["spots"])
                banks = Counter(row[0] for row in data["sections"])
                assert booked.keys() == spots.keys() and len(booked) > 1
                assert min(booked.values()) >= 2 and min(spots.values()) >= 2
                assert len(banks) >= 3 and min(banks.values()) >= 2
                if n == 16:
                    assert len(set(booked.values())) > 1
    assert workload.generate(1, 17) != workload.generate(2, 17)
    for n in (124, 511, 8192):
        schema(workload.generate(13, n), n)


if __name__ == "__main__":
    check()
