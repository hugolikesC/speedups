"""Check the query against independent totals for each equipment layout."""

import ast
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from workload import SOURCE, direct, generate


def check_query():
    assert SOURCE.isascii() and SOURCE.isprintable() and len(SOURCE) <= 800
    module = ast.parse((HERE / "workload.py").read_text(encoding="utf-8"))
    function, = (node for node in module.body
                 if isinstance(node, ast.FunctionDef) and node.name == "direct")
    result, = (node for node in function.body if isinstance(node, ast.Return))
    call = ast.parse(SOURCE, mode="eval").body
    assert ast.dump(call) == ast.dump(result.value)
    assert isinstance(call, ast.Call) and call.func.id == "sum"
    query, = call.args
    assert isinstance(query, ast.GeneratorExp)
    assert [g.iter.id for g in query.generators] == ["shows", "cues", "tiers", "jets"]
    assert [len(g.ifs) for g in query.generators] == [0, 1, 1, 1]
    assert sum(1 for _ in ast.walk(query.elt)) <= 64


def check_shape(data, n):
    assert type(data) is dict and set(data) == {"shows", "cues", "tiers", "jets"}
    assert all(type(name) is str for name in data)
    for table in data.values():
        assert type(table) is tuple and len(table) == n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -1000000 <= v <= 1000000 for v in row)


def check_links(data):
    for left, column, right in (("shows", 0, "cues"), ("cues", 1, "tiers"),
                                ("tiers", 1, "jets")):
        a = Counter(r[column] for r in data[left])
        b = Counter(r[0] for r in data[right])
        assert a.keys() == b.keys()
        assert len(a) > 1 and min(a.values()) >= 2 and min(b.values()) >= 2


def water_by_layout(data):
    performances = Counter()
    for program, scheduled, cancelled, _ in data["shows"]:
        performances[program] += scheduled - cancelled
    open_seconds = Counter()
    for program, channel, pulse_seconds, repeats in data["cues"]:
        open_seconds[channel] += performances[program] * pulse_seconds * repeats
    layout_seconds = Counter()
    for channel, layout, installed, offline in data["tiers"]:
        layout_seconds[layout] += (installed - offline) * open_seconds[channel]
    nominal = correction = 0
    for layout, outlets, flow, adjustment in data["jets"]:
        seconds = layout_seconds[layout] * outlets
        nominal += seconds * flow
        correction += seconds * adjustment
    return nominal + correction


def check():
    check_query()
    # Three actual performances, each using 7,920 ml and 156 ml on two channels.
    sample = {
        "shows": ((1, 3, 1, 1), (1, 2, 1, 2)),
        "cues": ((1, 5, 10, 2), (1, 6, 3, 1)),
        "tiers": ((5, 11, 3, 1), (6, 12, 1, 0)),
        "jets": ((11, 2, 100, -1), (12, 1, 50, 2)),
    }
    assert direct(sample) == water_by_layout(sample) == 24228
    for seed in (-5, 0, 1, 2, 91, 3761):
        for n in (1, 2, 3, 4, 5, 6, 7, 11, 16, 23, 32):
            data = generate(seed, n)
            check_shape(data, n)
            assert data == generate(seed, n)
            if n >= 16:
                check_links(data)
            answer = direct(data)
            assert type(answer) is int and answer == water_by_layout(data) > 0
    assert generate(1, 8) != generate(2, 8)
    # Generation and schema only, with no joins or pair comparisons.
    for n in (128, 1024, 8192):
        check_shape(generate(17, n), n)


if __name__ == "__main__":
    check()
