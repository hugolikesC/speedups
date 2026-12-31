"""Check the query against an explicit walk over potential first seats."""

import ast
import builtins
import inspect
import keyword
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import SOURCE, direct, generate


def syntax():
    assert type(SOURCE) is str and SOURCE.isascii() and len(SOURCE) <= 800
    assert SOURCE.splitlines() == [SOURCE]
    parsed = ast.parse(SOURCE, mode="eval").body
    written = ast.parse(inspect.getsource(direct)).body[0].body[-1]
    assert isinstance(written, ast.Return) and ast.dump(written.value) == ast.dump(parsed)
    assert isinstance(parsed, ast.Call) and parsed.func.id == "sum"
    assert not parsed.keywords and len(parsed.args) == 1
    gen = parsed.args[0]
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 2
    first, second = gen.generators
    assert not first.ifs and len(second.ifs) == 1
    test = second.ifs[0]
    assert isinstance(test, ast.Compare) and len(test.ops) == 1
    assert isinstance(test.ops[0], ast.LtE)
    names = set()
    for clause in gen.generators:
        assert not clause.is_async
        for node in (clause.target, clause.iter):
            assert isinstance(node, ast.Name)
            name = node.id
            assert name.isidentifier() and name[0].isalpha() and name.isascii()
            assert not keyword.iskeyword(name) and not hasattr(builtins, name)
            assert name not in names
            names.add(name)
    assert names == {"order", "block", "chart", "tickets"}


def schema(data, n):
    assert type(data) is dict and set(data) == {"chart", "tickets"}
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for record in table:
            assert type(record) is tuple and len(record) == 4
            assert all(type(x) is int and abs(x) <= 1_000_000 for x in record)
    location = None
    for section, row, start, width in data["chart"]:
        assert section >= 1 and 1 <= row <= 24 and 1 <= width <= 8
        assert start >= 1 and start + width <= 29
        if location == (section, row):
            assert start > end
        elif location is not None:
            assert location < (section, row)
        location = section, row
        end = start + width
    numbers = set()
    for number, size, adults, children in data["tickets"]:
        assert size == adults + children and 1 <= size <= 6
        assert adults >= 1 and 0 <= children <= 2
        assert 1 <= number <= n and number not in numbers
        numbers.add(number)


def enumerate_starts(data):
    result = 0
    multiple_orders = 0
    block_matches = [0] * len(data["chart"])
    for _, _, adults, children in data["tickets"]:
        choices = 0
        for i, (_, _, first, width) in enumerate(data["chart"]):
            stop = first + width
            found = False
            for seat in range(first, stop):
                last = seat + adults + children - 1
                if last < stop:
                    result += 1
                    found = True
            if found:
                choices += 1
                block_matches[i] += 1
        assert choices > 0
        multiple_orders += choices >= 2
    if len(block_matches) >= 16:
        assert multiple_orders >= 2
        assert sum(matches >= 2 for matches in block_matches) >= 2
    return result


def check():
    syntax()
    sample = {"chart": ((1, 1, 1, 1), (1, 1, 4, 3)),
              "tickets": ((1, 1, 1, 0), (2, 2, 2, 0))}
    assert direct(sample) == enumerate_starts(sample) == 6
    for seed in (-742, 0, 1, 2, 19, 733, 2**70 + 431):
        for n in (1, 2, 3, 4, 6, 8, 12, 16, 23, 32):
            data = generate(seed, n)
            schema(data, n)
            assert data == generate(seed, n)
            actual = direct(data)
            assert type(actual) is int and actual == enumerate_starts(data)
    schema(generate(191, 8192), 8192)


if __name__ == "__main__":
    check()
