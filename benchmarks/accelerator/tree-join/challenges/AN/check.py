"""Check hand-derived answers and show that each wrong equality is observable."""

from itertools import product
from math import prod
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


EXPECTED = {
    "position_decoy": (),
    "cross_column": ((5, 2, -12),),
    "label_collision": ((-2147483648, 3, 0), (0, 2, 0), (2147483647, 1, -4)),
    "split_siblings": ((0, 2, 28), (1, 1, -30), (2, 1, -10)),
    "shared_parent": ((1, 2, 0), (2, 1, 24)),
    "crossed_relay": ((-2, 2, -6), (-1, 1, 8)),
    "straight_relay": ((-2, 1, 12), (-1, 2, -4)),
    "twin_descendants": ((0, 4, 6), (1, 1, 45), (2, 2, 60)),
}

# Extra, incorrect constraints specified as two (table, column) pairs.
EXTRA = {
    "cross_column": ((0, 1), (1, 1)),
    "label_collision": ((0, 1), (1, 1)),
    "split_siblings": ((1, 2), (2, 2)),
    "shared_parent": ((1, 1), (2, 1)),
    "crossed_relay": ((0, 1), (2, 1)),
    "straight_relay": ((0, 2), (2, 1)),
    "twin_descendants": ((3, 3), (4, 3)),
}


def enumerate_choices(tables, edges, group, extra=None):
    terms = {}
    for rows in product(*tables):
        if any(rows[p][a] != rows[c][b] for c, (p, a, b) in enumerate(edges, 1)):
            continue
        if extra is not None:
            (i, a), (j, b) = extra
            if rows[i][a] != rows[j][b]:
                continue
        terms.setdefault(rows[0][group], []).append(prod(row[0] for row in rows))
    return tuple((k, len(v), sum(v)) for k, v in sorted(terms.items()))


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, tables, edges, group = case
    assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_]{1,45}", label)
    assert type(tables) is tuple and 1 <= len(tables) <= 12
    assert type(group) is int and 1 <= group <= 3
    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(v) is int for v in edge)
        p, a, b = edge
        assert 0 <= p < child and 1 <= a <= 3 and 1 <= b <= 3

    choices = magnitude = 1
    for table in tables:
        assert type(table) is tuple and len(table) <= 32
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(v) is int and -(1 << 31) <= v < (1 << 31) for v in row)
        size = max(1, len(table))
        choices *= size
        largest = max((abs(row[0]) for row in table), default=1)
        magnitude *= size * max(1, largest)
    assert choices <= 20000 and magnitude <= 2**55


def main():
    batch = tuple(cases())
    assert len(batch) == 8 and batch == tuple(cases())
    for case in batch:
        validate(case)
    assert {case[0] for case in batch} == set(EXPECTED)
    by_label = {}
    for label, tables, edges, group in batch:
        by_label[label] = tables
        correct = enumerate_choices(tables, edges, group)
        assert correct == EXPECTED[label], (label, correct)
        if label == "position_decoy":
            # No valid match exists. Replacing the key creates a false match.
            wrong = enumerate_choices(tables, ((0, 1, 1),), group)
        else:
            wrong = enumerate_choices(tables, edges, group, EXTRA[label])
        assert wrong != correct, label

    # The middle columns have equal distributions in the two relay cases.
    crossed = by_label["crossed_relay"][1]
    straight = by_label["straight_relay"][1]
    for a, b in zip(zip(*crossed), zip(*straight)):
        assert sorted(a) == sorted(b)
    assert EXPECTED["crossed_relay"] != EXPECTED["straight_relay"]
    print("All eight results verified and all eight wrong joins detected")


if __name__ == "__main__":
    main()
