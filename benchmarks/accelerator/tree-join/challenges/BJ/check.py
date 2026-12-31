"""Check input bounds and hand answers with independent enumeration."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(tables, edges, group):
    result = {}
    for rows in product(*tables):
        if any(rows[parent][a] != rows[c][b] for c, (parent, a, b) in enumerate(edges, 1)):
            continue
        key = rows[0][group]
        count, total = result.get(key, (0, 0))
        result[key] = count + 1, total + prod(row[0] for row in rows)
    return tuple((key, *result[key]) for key in sorted(result))


def validate(tables, edges, group):
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 1 <= group <= 3
    for c, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < c and 1 <= a <= 3 and 1 <= b <= 3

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


def check():
    expected = {
        "duplicate_leaf": ((-4, 2, 6),),
        "unit_sum": ((-4, 1, 3), (1, 3, 3)),
        "cancelled": ((-2147483648, 2, 0),),
        "siblings": ((8, 6, -12),),
        "unique_parent": ((-5, 3, -36),),
        "uneven_fanout": ((-8, 5, -8),),
        "root_groups": ((-2147483648, 5, -2), (2147483647, 4, 8)),
        "nested_choices": ((0, 15552, 15552),),
    }
    examples = tuple(cases())
    assert len(examples) == 8 and examples == tuple(cases())
    for example in examples:
        assert type(example) is tuple and len(example) == 4
        label, tables, edges, group = example
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
        assert label in expected
        validate(tables, edges, group)
        answer = reference(tables, edges, group)
        assert answer == expected.pop(label), (label, answer)
        # Even keeping every root once cannot produce enough contributions.
        assert sum(count for _, count, _ in answer) > len(tables[0])
    assert not expected


if __name__ == "__main__":
    check()
    print("All eight cases and exact answers passed")
