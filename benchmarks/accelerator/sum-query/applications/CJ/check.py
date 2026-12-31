"""Validate the comprehension and reconstruct the duration of each playlist."""

import ast
import builtins
import keyword
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def formula():
    assert type(SOURCE) is str and SOURCE.splitlines() == [SOURCE]
    assert "\n" not in SOURCE and "\r" not in SOURCE and len(SOURCE) <= 800
    query = ast.parse(SOURCE, mode="eval").body
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    fn, = [f for f in module.body if isinstance(f, ast.FunctionDef) and f.name == "direct"]
    result = fn.body[-1]
    assert isinstance(result, ast.Return) and ast.dump(query) == ast.dump(result.value)
    assert isinstance(query, ast.Call) and query.func.id == "sum" and not query.keywords
    gen, = query.args
    assert isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 4
    names = set()
    tables = set()
    for clause in gen.generators:
        name, table = clause.target.id, clause.iter.id
        for ident in (name, table):
            assert ident.isascii() and ident.isidentifier() and not ident.startswith("_")
            assert ident not in names and not keyword.iskeyword(ident)
            assert not hasattr(builtins, ident)
            names.add(ident)
        tables.add(table)
    assert tables == {"titles", "cards", "walls", "runs"}
    assert len(fn.body) == 5
    for binding in fn.body[:-1]:
        variable, = binding.targets
        assert binding.value.value.id == "data" and binding.value.slice.value == variable.id
        tables.remove(variable.id)
    assert not tables
    assert [len(c.ifs) for c in gen.generators] == [0, 1, 1, 1]
    assert [type(c.ifs[0].ops[0]) for c in gen.generators[1:]] == [ast.Eq, ast.GtE, ast.Eq]


def schema(seed, n):
    data = generate(seed, n)
    assert type(data) is dict and data == generate(seed, n)
    assert set(data) == {"titles", "cards", "walls", "runs"}
    assert len(data["cards"]) == n
    for table in data.values():
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1_000_000 <= v <= 1_000_000 for v in row)
    ids = {num for num, *_ in data["titles"]}
    assert len(ids) == len(data["titles"])
    for _, dwell, words, byline in data["titles"]:
        assert dwell == 3 + len(range(0, words + byline, 3))
    for num, pixels, extra, words in data["cards"]:
        assert num in ids and extra == len(range(0, words, 3))
        if pixels == 720:
            assert words == 0
        elif pixels == 1080:
            assert 6 <= words <= 18
        else:
            assert pixels == 1440 and 19 <= words <= 30
    zones = {row[0] for row in data["walls"]}
    assert zones == {row[0] for row in data["runs"]}
    assert all(height >= 720 and screens > 0 for _, height, screens, _ in data["walls"])
    assert all(loops > 0 and 0 <= fade <= 2 for _, loops, fade, _ in data["runs"])
    return data


def playlist_seconds(data):
    # Work from text lengths and screen schedules rather than stored dwell times.
    covers = {num: 3 + len(range(0, words + byline, 3))
              for num, _, words, byline in data["titles"]}
    total = 0
    for zone, loops, fade, _ in data["runs"]:
        for area, height, screens, _ in data["walls"]:
            if area != zone:
                continue
            playlist = []
            for num, required, _, words in data["cards"]:
                if required <= height:
                    playlist.append(covers[num] + len(range(0, words, 3)))
            # Each card overlaps its successor once, including the wraparound.
            cycle = sum(playlist) - len(playlist) * fade
            for _ in range(screens):
                for _ in range(loops):
                    total += cycle
    return total


def main():
    formula()
    hand = {
        "titles": ((3, 5, 2, 2), (9, 6, 6, 3)),
        "cards": ((3, 720, 0, 0), (9, 1080, 4, 12), (3, 1440, 7, 21)),
        "walls": ((0, 720, 2, 0), (0, 1080, 1, 1), (1, 1440, 1, 2)),
        "runs": ((0, 2, 1, 0), (0, 1, 0, 1), (1, 1, 2, 2)),
    }
    assert direct(hand) == playlist_seconds(hand) == 42 + 25 + 21
    for seed in (-17, 0, 1, 2, 11, 55, 123456, 2**32 - 1):
        for n in (1, 2, 4, 7, 10, 16, 19):
            data = schema(seed, n)
            if n >= 16:
                assert sum(w[0] == 0 for w in data["walls"]) >= 2
                assert sum(r[0] == 0 for r in data["runs"]) >= 2
                assert sum(c[1] == 720 for c in data["cards"]) >= 2
            actual = direct(data)
            assert type(actual) is int and actual == playlist_seconds(data) > 0, (seed, n)
    assert generate(1, 16) != generate(2, 16)
    schema(42, 8192)
    print("Formula, hand case, 56 generated queries and maximum-size generation passed")


if __name__ == "__main__":
    main()
