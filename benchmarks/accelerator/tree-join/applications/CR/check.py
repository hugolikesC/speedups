"""Validate replay tables and count combinations from their multiplicities."""

import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def check(seed, n):
    result = generate(seed, n)
    assert result == generate(seed, n)
    assert type(result) is tuple and len(result) == 3
    tables, edges, group = result
    assert type(tables) is tuple and 3 <= len(tables) <= 7
    assert type(group) is int and group == 3
    for table in tables:
        assert type(table) is tuple and 1 <= len(table) <= n
        for row in table:
            assert type(row) is tuple and len(row) == 4
            assert all(type(x) is int and -(1 << 31) <= x < (1 << 31) for x in row)
            assert -2 <= row[0] <= 2

    assert type(edges) is tuple and len(edges) == len(tables) - 1
    for child, edge in enumerate(edges, 1):
        assert type(edge) is tuple and len(edge) == 3
        assert all(type(x) is int for x in edge)
        parent, a, b = edge
        assert 0 <= parent < child and 1 <= a <= 3 and 1 <= b <= 3
        assert {row[a] for row in tables[parent]} == {row[b] for row in tables[child]}

    assert edges == ((0, 1, 3), (1, 2, 1), (1, 2, 3), (0, 1, 1))
    sessions, phases, cpu, gpu, pacing = tables
    assert len(cpu) == n
    arenas = {s[1]: s[group] for s in sessions}
    assert len(arenas) == len(sessions)
    assert len({p[2] for p in phases}) == len(phases)
    assert all(s[0] in (-1, 1) and 0 <= s[group] < 12 for s in sessions)
    assert all(p[0] == (2 if p[1] == 1 else 1) for p in phases)
    assert all(w[0] in (0, 1) for w in pacing)

    # A phase supplies independent choices of CPU and GPU summaries.
    # Each such pair can join each pacing window of the same session.
    cpu_freq = Counter(row[1] for row in cpu)
    gpu_freq = Counter(row[3] for row in gpu)
    windows = Counter(row[1] for row in pacing)
    counts = Counter()
    for _, _, phase, session in phases:
        assert 1 <= cpu_freq[phase] <= 6
        assert 1 <= gpu_freq[phase] <= min(4, cpu_freq[phase])
        assert 1 <= windows[session] <= 4
        counts[arenas[session]] += cpu_freq[phase] * gpu_freq[phase] * windows[session]
    total = sum(counts.values())
    assert n <= total <= 16 * n < 4_000_000
    if n == 1:
        assert total == 1
    if n == 1024:
        assert 1_000 <= total <= 500_000


if __name__ == '__main__':
    for seed in (1, 2, 23, 77):
        for n in (1, 25, 1024, 8192):
            check(seed, n)
    assert generate(1, 25) != generate(2, 25)
    for n in (0, 8193):
        try:
            generate(1, n)
        except ValueError:
            continue
        raise AssertionError("accepted an invalid capture budget")
    print('Replay table and grouped count checks passed.')
