"""Validate the static expression and replay tiny teaching calendars."""

import ast
import builtins
from collections import Counter, defaultdict
from keyword import iskeyword
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def field(node):
    assert isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)
    assert isinstance(node.slice, ast.Constant) and type(node.slice.value) is int
    assert 0 <= node.slice.value < 4
    return node.value.id


def arithmetic(node, names):
    if isinstance(node, ast.Subscript):
        names.add(field(node))
        return 1, 1, 1
    assert isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mult, ast.Sub))
    n, d, x = arithmetic(node.left, names)
    m, e, y = arithmetic(node.right, names)
    return 1 + n + m, 1 + max(d, e), x * y if isinstance(node.op, ast.Mult) else x + y


def check_source():
    assert type(SOURCE) is str and len(SOURCE) <= 800 and SOURCE.splitlines() == [SOURCE]
    module = ast.parse(Path(__file__).with_name("workload.py").read_text(encoding="utf-8"))
    literal, = [s.value for s in module.body if isinstance(s, ast.Assign)
                and isinstance(s.targets[0], ast.Name) and s.targets[0].id == "SOURCE"]
    assert isinstance(literal, ast.Constant) and literal.value == SOURCE
    function, = [s for s in module.body if isinstance(s, ast.FunctionDef) and s.name == "direct"]
    returned, = [s.value for s in function.body if isinstance(s, ast.Return)]
    statement, = ast.parse(SOURCE).body
    assert isinstance(statement, ast.Expr)
    call = statement.value
    assert ast.dump(call) == ast.dump(returned)
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "sum" and not call.keywords
    comp, = call.args
    assert isinstance(comp, ast.GeneratorExp) and len(comp.generators) == 3
    rows, tables = set(), set()
    for i, clause in enumerate(comp.generators):
        assert not clause.is_async
        assert isinstance(clause.target, ast.Name) and isinstance(clause.iter, ast.Name)
        row, table = clause.target.id, clause.iter.id
        for name in (row, table):
            assert name.isascii() and name.isidentifier() and not name.startswith("_")
            assert not iskeyword(name) and not hasattr(builtins, name)
        assert len(clause.ifs) == int(i != 0)
        for condition in clause.ifs:
            assert isinstance(condition, ast.Compare) and len(condition.ops) == 1
            assert isinstance(condition.ops[0], ast.Eq)
            pair = {field(condition.left), field(condition.comparators[0])}
            assert row in pair and len(pair & rows) == 1
        rows.add(row)
        tables.add(table)
    assert len(rows | tables) == 6 and tables == {"bookings", "blocks", "slots"}
    names = set()
    count, depth, terms = arithmetic(comp.elt, names)
    assert count <= 64 and depth <= 16 and terms == 12 and names == rows


def check_tables(data, n):
    assert type(data) is dict and set(data) == {"bookings", "blocks", "slots"}
    assert len(data["bookings"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in row)
    assert all(0 <= gone <= places for _, _, places, gone in data["bookings"])
    assert all(0 <= closed < weeks for _, _, weeks, closed in data["blocks"])
    assert all(0 <= start < end <= 10080 and 0 <= pause < end - start
               for _, start, end, pause in data["slots"])


def check_sharing(data):
    parties = Counter(row[1] for row in data["bookings"] if row[2] > row[3])
    courses = Counter(row[0] for row in data["blocks"])
    patterns = Counter(row[1] for row in data["blocks"])
    periods = Counter(row[0] for row in data["slots"])
    assert parties.keys() == courses.keys() and periods.keys() == patterns.keys()
    assert all(parties[k] > 1 and courses[k] > 1 for k in parties)
    assert all(periods[k] > 1 and patterns[k] > 1 for k in periods)


def replay(data):
    # Expand the open weeks into individual sessions, then assign a copy of
    # each course calendar to every learner who kept their place.
    weekly = defaultdict(list)
    for pattern, start, finish, pause in data["slots"]:
        weekly[pattern].append(finish - start - pause)
    calendar = defaultdict(list)
    for course, pattern, weeks, closed in data["blocks"]:
        for _ in range(closed, weeks):
            calendar[course].extend(weekly[pattern])
    minutes = 0
    for _, course, places, gone in data["bookings"]:
        for _ in range(gone, places):
            minutes += sum(calendar[course])
    return minutes


def main():
    check_source()
    for seed in (0, 1, 13, 37, -31, 2**50 + 15):
        for n in (1, 2, 3, 7, 8, 9, 12, 16, 17, 24, 27, 33):
            data = generate(seed, n)
            check_tables(data, n)
            assert data == generate(seed, n)
            if n >= 16:
                check_sharing(data)
            result = direct(data)
            assert type(result) is int and result == replay(data) > 0
    fixture = {
        "bookings": ((1, 11, 4, 1), (2, 11, 1, 0), (3, 12, 3, 3), (4, 13, 2, 0)),
        "blocks": ((11, 20, 3, 1), (11, 21, 4, 1), (12, 20, 1, 0), (13, 20, 2, 0)),
        "slots": ((20, 400, 460, 5), (20, 1000, 1050, 5), (21, 600, 645, 5)),
    }
    assert direct(fixture) == replay(fixture) == 1680
    check_tables(generate(19, 8192), 8192)
    print("Syntax, 72 tiny calendars, the 1680-minute example and maximum-size generation passed.")


if __name__ == "__main__":
    main()
