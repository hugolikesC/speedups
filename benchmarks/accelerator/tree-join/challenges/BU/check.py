"""Validate every case and check the effect of filling all empty tables."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(tables, edges, group):
    answers = {}
    for choice in product(*tables):
        for child, (parent, a, b) in enumerate(edges, 1):
            if choice[parent][a] != choice[child][b]:
                break
        else:
            key = choice[0][group]
            count, total = answers.get(key, (0, 0))
            answers[key] = count + 1, total + prod(row[0] for row in choice)
    return tuple((key, *answers[key]) for key in sorted(answers))


def validate(item):
    assert type(item) is tuple and len(item) == 4
    label, tables, edges, group = item
    assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(group) is int and 1 <= group <= 3
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        p, a, b = edge
        assert 0 <= p < child and 1 <= a <= 3 and 1 <= b <= 3
    choices = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        largest = 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(2**31) <= x < 2**31 for x in row)
            largest = max(largest, abs(row[0]))
        choices *= max(1, len(table))
        bound *= max(1, len(table)) * largest
    assert choices <= 20_000 and bound <= 2**55


def main():
    inputs = tuple(cases())
    assert len(inputs) == 8 and inputs == tuple(cases())
    low, high = -(2**31), 2**31 - 1
    zero = ((low, 2048, 0), (high, 1024, 0))
    # Hand answers after placing one neutral row in every empty table.
    filled = {
        "lone_empty": ((0, 1, 1),),
        "empty_root_with_descendants": ((0, 8, 8),),
        "empty_first_sibling": ((low, 8, -16), (high, 4, 4)),
        "empty_last_sibling": ((low, 8, -16), (high, 4, 4)),
        "empty_chain_interior": ((low, 2048, 4096), (high, 1024, -1024)),
        "empty_side_branches": ((low, 16, 32), (high, 8, -8)),
        "empty_final_leaf": ((low, 2048, 4096), (high, 1024, -1024)),
        "zero_weight_final_leaf": zero,
    }
    positions = set()
    for item in inputs:
        validate(item)
        label, tables, edges, group = item
        positions.update(i for i, table in enumerate(tables) if not table)
        expected = zero if label == "zero_weight_final_leaf" else ()
        assert reference(tables, edges, group) == expected, label
        repaired = tuple(table or ((1, 0, 0, 0),) for table in tables)
        assert reference(repaired, edges, group) == filled.pop(label), label
    assert not filled and positions == set(range(12))
    assert inputs[-2][1][:-1] == inputs[-1][1][:-1]
    assert inputs[-2][2:] == inputs[-1][2:]
    print("All eight cases and their filled controls passed.")


if __name__ == "__main__":
    main()
