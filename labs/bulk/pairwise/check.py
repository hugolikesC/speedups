"""Exhaustive and adversarial tests using a separate record-by-record oracle."""
from __future__ import annotations

from itertools import combinations, product
import json
from pathlib import Path
from random import Random

if __package__:
    from .bench import adaptive, direct, fixed_four, fixture, grouped
    from .oracle import tally
    from .pairwise import Column, Joint, PairIndex, membership, records
else:
    from bench import adaptive, direct, fixed_four, fixture, grouped
    from oracle import tally
    from pairwise import Column, Joint, PairIndex, membership, records


def require(value, reason):
    if not value:
        raise AssertionError(reason)


def verify(columns, masks):
    packed = [Column.from_codes(c) for c in columns]
    for c, col in zip(columns, packed):
        values = [{'0': False, '1': True, '?': None}[x] for x in c]
        require(col == Column.from_values(values) == Column.from_codes(c.encode()), 'packing')
        expected_known = sum(1 << i for i, x in enumerate(c) if x != '?')
        expected_true = sum(1 << i for i, x in enumerate(c) if x == '1')
        require((col.known, col.true) == (expected_known, expected_true), 'record order')
    bits = [membership(m) for m in masks]
    for m, b in zip(masks, bits):
        require(b == sum(1 << i for i, x in enumerate(m) if x == '1'), 'cohort order')
    index = PairIndex(iter(packed), iter(bits))
    all_rows = list(index.all_pairs())
    require(sorted(index.grouped_pairs()) == all_rows, 'grouped pair disagreement')
    order = list(combinations(range(len(columns)), 2))
    require([(i, j) for i, j, _ in all_rows] == order, 'wrong pair order')
    for i, j, rows in all_rows:
        require(rows == index.compare(i, j), 'all_pairs and compare disagree')
    checked = 0
    for i, a in enumerate(columns):
        for j, b in enumerate(columns):
            rows = index.compare(i, j)
            require(len(rows) == len(masks), 'wrong cohort count')
            reverse = index.compare(j, i)
            for group, row, other in zip(masks, rows, reverse):
                expected = tally(a, b, group)
                require(row == expected, (a, b, group, row, expected))
                require(row.transpose() == other, 'transpose')
                require(sum(row) == group.count('1') == row.matched + row.unknown,
                        'total count')
                require(row.unknown == row.left_only + row.right_only + row.uu,
                        'unknown count')
                require((row.wins, row.losses, row.ties) ==
                        (expected[1], expected[3], expected[0]+expected[4]), 'comparison')
                require(row.wins+row.losses+row.ties == row.matched, 'partition')
                checked += 1
    return checked


def exact():
    checked = 0
    for n in range(5):
        columns = [''.join(x) for x in product('10?', repeat=n)]
        masks = [''.join(x) for x in product('01', repeat=n)]
        checked += verify(columns, masks)
    return checked


def boundaries():
    checked = 0
    rng = Random(8675309)
    for n in (1, 2, 7, 8, 9, 29, 30, 31, 32, 33, 59, 60, 61, 63, 64, 65, 127, 128, 129, 1025):
        # Complementary known sets, equal counts on different supports,
        # nested known sets, a shared unknown mask and exact duplicates.
        a = ''.join(rng.choice('10?') for _ in range(n))
        b = ''.join('?' if x == '?' else rng.choice('01') for x in a)
        c = ''.join('1' if x == '?' else '?' for x in a)
        d = ''.join(rng.choice('01') for _ in range(n))
        e = ''.join(rng.choice('01??') for _ in range(n))
        groups = ['1'*n, '0'*n, '1'+'0'*(n-1), '0'*(n-1)+'1', '1'*n,
                  ''.join(rng.choice('01') for _ in range(n))]
        checked += verify([a, b, c, d, e, a, '?'*n], groups)
    checked += verify(['10?1', '?010', '011?'], [])
    large = '?'*16383
    checked += verify([large+'1', large+'0'], ['0'*16383+'1', '1'*16384])
    checked += verify(['1?0?', '?1?0', '10??', '0?1?'], ['1111', '0011', '1100', '1001'])
    checked += verify(['111?', '0010', '???0'], ['1100', '1010', '1110'])
    for regime in ('complete', 'shared', 'two_groups', 'nested', 'independent'):
        data = fixture(regime, 256, 10, 17)
        require(direct(*data) == adaptive(*data) == fixed_four(*data) == grouped(*data),
                ('benchmark implementation', regime))
    return checked


def examples():
    data = json.loads(Path(__file__).with_name('example.json').read_text())
    rows = list(records(data))
    require(len(rows) == 9, 'wrong number of example results')
    key = lambda row: (row['left'], row['right'], row['cohort'])
    require(sorted(records(data, True), key=key) == sorted(rows, key=key), 'named grouping')
    first = rows[0]
    require(first['left'] == 'A' and first['right'] == 'B' and first['cohort'] == 'all', 'labels')
    require([first[k] for k in Joint._fields] == [1]*9, 'nine distinct categories')
    require((first['wins'], first['losses'], first['ties'], first['matched'], first['unknown'])
            == (1, 1, 2, 4, 5), 'example counts')
    for row in rows:
        actual = tuple(row[k] for k in Joint._fields)
        expected = tally(data['columns'][row['left']], data['columns'][row['right']],
                         data['cohorts'][row['cohort']])
        require(actual == expected, 'example output')


def bad_inputs():
    col = Column(3, 7, 1)
    index = PairIndex([col], [7])
    bad = [
        lambda: Column(-1, 0, 0), lambda: Column(0, 1, 1), lambda: Column(3, 2, 1),
        lambda: Column(3, -1, 0), lambda: Column(3, 7, -1), lambda: Column(True, 0, 0),
        lambda: Column(3, 7, 8), lambda: Column.from_codes('01x'), lambda: Column.from_codes(1),
        lambda: Column.from_codes('0_1'), lambda: Column.from_codes('１'),
        lambda: Column.from_values([0]), lambda: Column.from_values(['']),
        lambda: membership('1?'), lambda: membership(' 1'), lambda: membership('+1'),
        lambda: PairIndex([], []), lambda: PairIndex([col, Column(4, 7, 1)], []),
        lambda: PairIndex([col], [8]), lambda: PairIndex([col], [True]),
        lambda: PairIndex([col], [-1]), lambda: index.compare(-1, 0),
        lambda: index.compare(0, 1), lambda: index.compare(0, False),
        lambda: list(records({'columns': {'a': '0'}, 'cohorts': {'g': '10'}})),
        lambda: list(records({'columns': [], 'cohorts': {}})), lambda: list(records({})),
    ]
    for i, trial in enumerate(bad):
        try:
            trial()
        except (IndexError, ValueError, TypeError):
            continue
        raise AssertionError(('accepted malformed case', i))
    return len(bad)


if __name__ == '__main__':
    examples()
    print('Exhaustive tables', exact(), 'boundary tables', boundaries(),
          'rejected invalid requests', bad_inputs())
