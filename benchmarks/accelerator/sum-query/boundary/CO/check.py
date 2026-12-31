"""Verify the literal query and compare with separate weekday rate cards."""

import ast
from collections import Counter, defaultdict
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_source():
    assert type(SOURCE) is str and 0 < len(SOURCE) <= 800
    assert all(32 <= ord(c) <= 126 for c in SOURCE)
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn, = (n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == "direct")
    actual, = (n.value for n in fn.body if isinstance(n, ast.Return))
    target = ast.parse(SOURCE, mode="eval").body
    assert ast.dump(actual) == ast.dump(target)
    assert target.func.id == "sum" and len(target.args) == 1
    gen = target.args[0]
    assert len(gen.generators) == 4
    assert isinstance(gen.generators[-1].ifs[0].ops[0], ast.Lt)


def check_shape(data, n):
    assert type(data) is dict
    assert set(data) == {"leases", "layouts", "components", "calendar"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        sample = table if n <= 32 else (table[0], table[n//2], table[-1])
        for row in sample:
            assert type(row) is tuple and len(row) == 4
            assert all(type(field) is int and abs(field) <= 1000000 for field in row)


def invoices(data):
    # Price one complete bench on each type of day from individual items.
    cards = defaultdict(list)
    for model, quantity, price, credit in data["components"]:
        for _ in range(quantity):
            cards[model].append((price, price - credit))
    bay = defaultdict(list)
    for layout, model, count, _ in data["layouts"]:
        for _ in range(count):
            bay[layout].extend(cards[model])

    days = sorted(data["calendar"])
    total = 0
    for layout, release, bays, _ in data["leases"]:
        active = [weekend for _, charged, weekend, _ in days[:release] if charged]
        for day_type in (0, 1):
            daily = sum(pair[day_type] for pair in bay[layout])
            total += daily * bays * active.count(day_type)
    return total


def main():
    check_source()
    # Three benches cost 21 cents each on Friday and 17 each on Saturday.
    # One lease returns on Saturday. Sunday is waived for the last lease.
    manual = {
        "leases": ((4, 1, 1, 0), (4, 2, 1, 1), (4, 3, 1, 2)),
        "layouts": ((4, 8, 1, 0), (4, 8, 1, 1), (4, 8, 1, 2)),
        "components": ((8, 1, 10, 2), (8, 2, 5, 1), (8, 1, 1, 0)),
        "calendar": ((0, 1, 0, 4), (1, 1, 1, 5), (2, 0, 1, 6)),
    }
    assert direct(manual) == invoices(manual) == 291
    for seed in (-217, 0, 1, 8, 23, 193, 7011):
        for n in (1, 2, 3, 4, 6, 8, 11, 16, 19, 25):
            data = generate(seed, n)
            check_shape(data, n)
            assert data == generate(seed, n)
            assert sorted(r[0] for r in data["calendar"]) == list(range(n))
            answer = direct(data)
            assert type(answer) is int and answer == invoices(data) and answer > 0
            if n >= 16:
                for parent, field, child in (("leases", 0, "layouts"),
                                             ("layouts", 1, "components")):
                    a = Counter(r[field] for r in data[parent])
                    b = Counter(r[0] for r in data[child])
                    assert a.keys() == b.keys()
                    assert any(a[key] > 1 and b[key] > 1 for key in a)
    assert generate(1, 5) != generate(2, 5)
    for n in (128, 739, 8192):
        check_shape(generate(212, n), n)


if __name__ == "__main__":
    main()
