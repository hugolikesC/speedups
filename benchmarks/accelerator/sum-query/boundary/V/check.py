"""Check the query against individual whole-minute booking options."""

import ast
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import workload


def check_expression():
    source = workload.SOURCE
    assert type(source) is str and source.isascii()
    assert len(source) <= 800 and source.splitlines() == [source] and source == source.strip()
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    direct, = (f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct")
    result = direct.body[-1]
    assert isinstance(result, ast.Return)
    assert ast.dump(result.value) == ast.dump(ast.parse(source, mode="eval").body)


def check_schema(data, n, indices):
    assert type(data) is dict and data.keys() == {"panels", "windows"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for i in indices:
            row = table[i]
            assert type(row) is tuple and len(row) == 4 and row[0] == i + 1
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)
    for i in indices:
        _, count, minutes, kind = data["panels"][i]
        assert 1 <= count <= 4 and 1 <= kind <= 5
        assert minutes == (5, 10, 15, 20, 30)[kind - 1]
        _, opens, allowance, booths = data["windows"][i]
        assert 0 <= opens < opens + allowance <= 1440 and 1 <= booths <= 3


def enumerate_options(data):
    total = 0
    for _, opens, available, booths in data["windows"]:
        closes = opens + available
        for start in range(opens, closes):
            for _, speakers, duration, _ in data["panels"]:
                if start + duration <= closes:
                    for _speaker in range(speakers):
                        for _booth in range(booths):
                            total += 1
    return total


def check():
    check_expression()
    # Only the two speakers who fit exactly can use the three booths.
    boundary = {"panels": ((1, 2, 10, 2), (2, 1, 15, 3)),
                "windows": ((1, 480, 10, 3), (2, 535, 5, 2))}
    assert workload.direct(boundary) == enumerate_options(boundary) == 6
    for seed in (-12, 0, 1, 71, 2**70 + 5):
        for n in range(1, 17):
            data = workload.generate(seed, n)
            check_schema(data, n, range(n))
            assert data == workload.generate(seed, n)
            answer = workload.direct(data)
            assert type(answer) is int and answer == enumerate_options(data)
            assert answer > 0
            if n == 16:
                needs = [panel[2] for panel in data["panels"]]
                slots = [window[2] for window in data["windows"]]
                assert sorted(needs)[1] <= sorted(slots)[-2]
                assert max(needs) > min(slots)
                assert len(set(sum(s >= r for s in slots) for r in needs)) > 1
    check_schema(workload.generate(29, 8192), 8192, (0, 4095, 8191))


if __name__ == "__main__":
    check()
