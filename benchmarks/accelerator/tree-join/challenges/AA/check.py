"""Validate every case before direct enumeration of its row choices."""

import re
import sys
from itertools import product
from math import prod
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def validate(tables, edges, group):
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    assert type(group) is int and 1 <= group <= 3
    size = bound = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        peak = 1
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
            peak = max(peak, abs(row[0]))
        size *= max(1, len(table))
        bound *= max(1, len(table)) * peak
    assert size <= 20_000 and bound <= 2**55

    root_cols = []
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        p, a, b = edge
        assert 0 <= p < child and 1 <= a <= 3 and 1 <= b <= 3
        if p == 0:
            root_cols.append(a)
    assert len(root_cols) > len(set(root_cols))


def reference(tables, edges, group):
    result = {}
    for choice in product(*tables):
        if all(choice[p][a] == choice[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            label = choice[0][group]
            count, total = result.get(label, (0, 0))
            result[label] = count + 1, total + prod(row[0] for row in choice)
    return tuple((k, *result[k]) for k in sorted(result))


def main():
    high = (1 << 31) - 1
    wide = -(2 * high - 1) * 3**8 * 1023
    assert abs(wide) > 2**53 and wide % 2 == 1
    expected = {
        "pairwise_only": (),
        "unequal_copies": ((-7, 48, -288), (9, 2, 24)),
        "zero_still_matches": ((-10, 4, 0), (7, 1, 0), (8, 1, -18)),
        "crossed_labels": ((-4, 2, 32), (5, 4, -38)),
        "four_roles": ((-8, 16, 10), (7, 1, -36)),
        "filtered_branches": ((10, 4, -64),),
        "extra_root_key": ((-5, 4, -24), (6, 2, -144), (7, 4, 0)),
        "eleven_siblings": ((high, 2 * 3**8, wide),),
    }
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    seen = set()
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, tables, edges, group = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
        assert label not in seen
        seen.add(label)
        validate(tables, edges, group)
        answer = reference(tables, edges, group)
        assert answer == expected[label], (label, answer)
    assert seen == expected.keys()
    print("All eight cases passed both size bounds and exhaustive answer checks.")


if __name__ == "__main__":
    main()
