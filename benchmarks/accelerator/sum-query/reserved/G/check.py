"""Validate generation, expression identity and small survey totals."""

import ast
import inspect
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def syntax():
    assert SOURCE.isascii() and SOURCE.splitlines() == [SOURCE] and len(SOURCE) <= 800
    query, = ast.parse(SOURCE).body
    fn, = ast.parse(inspect.getsource(direct)).body
    returned = fn.body[-1]
    assert isinstance(query, ast.Expr) and isinstance(returned, ast.Return)
    assert ast.dump(query.value) == ast.dump(returned.value)
    clauses = query.value.args[0].generators
    assert [clause.iter.id for clause in clauses] == ["rooms", "sections", "days"]
    assert not clauses[0].ifs
    for clause in clauses[1:]:
        condition, = clause.ifs
        comparison, = condition.ops
        assert isinstance(comparison, ast.Eq)


def sample(seed, n):
    data = generate(seed, n)
    assert data == generate(seed, n)
    assert type(data) is dict and set(data) == {"rooms", "sections", "days"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(value) is int and abs(value) <= 1_000_000 for value in row)
    room_ids = {room[0] for room in data["rooms"]}
    assert len(room_ids) == n
    for room, width, height, excluded in data["sections"]:
        assert room in room_ids and 0 <= excluded < width * height
    for room, public, setup, security in data["days"]:
        assert room in room_ids and min(public, setup, security) >= 0
        assert public + setup + security == 1440
    if n >= 16:
        walls = Counter(row[0] for row in data["sections"])
        days = Counter(row[0] for row in data["days"])
        assert any(walls[k] >= 2 and days[k] >= 2 for k in room_ids)
    return data


def by_mode(data):
    # Sum area and time independently, then account for each light setting.
    area = Counter()
    minutes = {}
    for room, width, height, excluded in data["sections"]:
        area[room] += width * height
        area[room] -= excluded
    for room, *durations in data["days"]:
        for mode, duration in enumerate(durations):
            key = room, mode
            minutes[key] = minutes.get(key, 0) + duration
    result = 0
    for room, *levels in data["rooms"]:
        for mode, lux in enumerate(levels):
            result += area[room] * minutes.get((room, mode), 0) * lux
    return result


def main():
    syntax()
    # Two equal sections and two equal days each represent distinct records.
    hand = {
        "rooms": ((3, 50, 200, 2), (6, 75, 300, 5), (8, 150, 200, 0)),
        "sections": ((3, 20, 25, 100), (6, 40, 30, 0), (3, 20, 25, 100)),
        "days": ((3, 400, 40, 1000), (3, 400, 40, 1000), (8, 360, 0, 1080)),
    }
    assert direct(hand) == by_mode(hand) == 48_000_000
    for n in range(1, 25):
        for seed in (-13*n, 0, 2003*n + 1):
            data = sample(seed, n)
            result = direct(data)
            assert type(result) is int and result == by_mode(data), (n, seed)
    sample(9327, 8192)
    print("Passed syntax, schema, repeatability, 72 small surveys and a duplicate example.")


if __name__ == "__main__":
    main()
