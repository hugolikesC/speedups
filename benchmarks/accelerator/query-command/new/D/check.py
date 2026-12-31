"""Static query validation and independent ticket accounting."""

import ast
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def syntax():
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    assignment, = (node for node in module.body if isinstance(node, ast.Assign))
    assert assignment.targets[0].id == "SOURCE"
    assert isinstance(assignment.value, ast.Constant) and assignment.value.value == SOURCE
    assert len(SOURCE) <= 800 and all(32 <= ord(ch) <= 126 for ch in SOURCE)
    function, = (node for node in module.body if isinstance(node, ast.FunctionDef)
                 and node.name == "direct")
    result, = (node.value for node in ast.walk(function) if isinstance(node, ast.Return))
    query = ast.parse(SOURCE, mode="eval").body
    assert ast.dump(query) == ast.dump(result)
    assert isinstance(query, ast.Call) and query.func.id == "sum"
    generator, = query.args
    assert isinstance(generator, ast.GeneratorExp)
    assert [g.iter.id for g in generator.generators] == ["sticker_bins", "charm_bins"]
    assert all(not g.ifs for g in generator.generators)


def sample(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and set(data) == {"sticker_bins", "charm_bins"}
    assert data == generate(seed, n)
    for name, capacity in (("sticker_bins", 60), ("charm_bins", 30)):
        rows = data[name]
        assert type(rows) is tuple and len(rows) == n
        prices = {}
        active = 0
        for row in rows:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and abs(x) <= 10**6 for x in row)
            code, stocked, held, tickets = row
            assert 0 <= held <= stocked <= capacity and tickets > 10
            assert prices.setdefault(code, tickets) == tickets
            active += stocked > held
        assert active >= min(n, 2)
        if n >= 16:
            assert 1 < len(prices) < n
    return data


def by_item(data):
    # List each unclaimed physical item once. Every sticker appears in one
    # draw per charm and vice versa. Apply the discount to the draw count.
    stickers, charms = ([price for _, count, held, price in data[name]
                         for _ in range(held, count)]
                        for name in ("sticker_bins", "charm_bins"))
    gross = sum(stickers) * len(charms) + sum(charms) * len(stickers)
    return gross - 10 * len(stickers) * len(charms)


def main():
    syntax()
    example = {
        "sticker_bins": ((1000, 3, 1, 15), (1000, 1, 0, 15), (1001, 1, 1, 25)),
        "charm_bins": ((5000, 2, 1, 35), (5001, 3, 1, 55), (5002, 0, 0, 65)),
    }
    assert direct(example) == by_item(example) == 3 * 40 + 6 * 60
    for seed in (0, 1, -9, 34159, 973001, 2**80 + 73):
        for n in (*range(1, 13), 16, 27, 48, 96):
            data = sample(seed, n)
            answer = direct(data)
            assert type(answer) is int and answer == by_item(data), (seed, n)
    # Only generate and check individual rows at large sizes.
    sample(-735, 512)
    sample(4941, 8192)
    print("Passed syntax, hand example, 96 small queries and large generation checks")


if __name__ == "__main__":
    main()
