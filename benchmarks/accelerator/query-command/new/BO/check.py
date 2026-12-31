"""Check the expression and compare tiny schedules with a clock-based model."""

import ast
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from workload import SOURCE, direct, generate


def check_source():
    assert type(SOURCE) is str and 0 < len(SOURCE) <= 800
    assert all(32 <= ord(c) <= 126 for c in SOURCE)
    original = ast.parse(SOURCE, mode="eval").body
    module = ast.parse((here / "workload.py").read_text(encoding="ascii"))
    fn, = (node for node in module.body
           if isinstance(node, ast.FunctionDef) and node.name == "direct")
    assert isinstance(fn.body[-1], ast.Return)
    assert ast.dump(fn.body[-1].value) == ast.dump(original)
    assert isinstance(original, ast.Call) and original.func.id == "sum"
    generator, = original.args
    assert isinstance(generator, ast.GeneratorExp)
    clauses = generator.generators
    assert [c.iter.id for c in clauses] == ["bookings", "finishes", "changeovers"]
    assert [len(c.ifs) for c in clauses] == [0, 1, 1]
    assert isinstance(clauses[1].ifs[0].ops[0], ast.Eq)
    assert isinstance(clauses[2].ifs[0].ops[0], ast.Lt)


def check_shape(data, n):
    assert type(data) is dict and set(data) == {"bookings", "finishes", "changeovers"}
    indices = range(n) if n <= 64 else (0, 1, n // 3, n // 2, n - 2, n - 1)
    for name, table in data.items():
        assert type(name) is str and type(table) is tuple and len(table) == n
        for i in indices:
            row = table[i]
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
    for i in indices:
        hall, courts, start, stop = data["bookings"][i]
        due, site, actual, delay = data["finishes"][i]
        earlier, later, spare, sample = data["changeovers"][i]
        assert 1 <= hall <= (n + 31) // 32 and 1 <= site <= (n + 31) // 32
        assert 1 <= courts <= 6 and 0 <= start < stop <= 1440
        assert 30 <= stop - start <= 120
        assert 0 <= due <= 1440 and 0 <= actual <= 1440
        assert -12 <= actual - due == delay <= 25
        assert 0 <= earlier <= later <= 1440 and later - earlier == spare
        assert 1 <= sample <= n
    if 16 <= n <= 64:
        assert sum(b[0] == 1 for b in data["bookings"]) >= 2
        assert sum(f[1] == 1 and f[3] > 0 for f in data["finishes"]) >= 2
        assert sum(g[2] == 0 for g in data["changeovers"]) >= 2


def lost_by_clock(data):
    # Reconstruct the time still usable from the clocks alone. The stored
    # offsets and gaps used by the query play no part in this calculation.
    lost = 0
    for earlier, later, _, _ in data["changeovers"]:
        for due, site, actual, _ in data["finishes"]:
            release = earlier + (actual - due)
            for hall, courts, start, stop in data["bookings"]:
                if hall == site:
                    duration = stop - start
                    usable = len(range(max(later, release), later + duration))
                    lost += courts * (duration - usable)
    return lost


def main():
    check_source()
    fixture = {
        "bookings": ((1, 2, 540, 600), (1, 2, 540, 600),
                     (2, 3, 600, 645), (3, 1, 600, 630)),
        "finishes": ((540, 1, 550, 10), (590, 2, 595, 5),
                     (540, 2, 538, -2), (530, 9, 550, 20)),
        "changeovers": ((540, 540, 0, 1), (630, 635, 5, 2),
                        (620, 630, 10, 3), (720, 725, 5, 4)),
    }
    assert direct(fixture) == lost_by_clock(fixture) == 95
    for seed in (-17, 0, 1, 14, 372, 987654321):
        for n in (1, 2, 3, 4, 5, 6, 8, 12, 16):
            data = generate(seed, n)
            check_shape(data, n)
            assert data == generate(seed, n)
            result = direct(data)
            assert type(result) is int and result == lost_by_clock(data) and result > 0
        # Short prefixes from a larger survey also exercise hall mismatches
        # without increasing the number of rows in the direct calculation.
        survey = generate(seed, 96)
        for n in (2, 4, 6, 8):
            sample = {name: rows[:n] for name, rows in survey.items()}
            assert direct(sample) == lost_by_clock(sample)
    data = generate(23, 33)
    check_shape(data, 33)
    assert data == generate(23, 33) and data != generate(24, 33)
    assert direct(data) == lost_by_clock(data)
    for n in (257, 1024, 8192):
        check_shape(generate(112, n), n)


if __name__ == "__main__":
    main()
