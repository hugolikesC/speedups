"""Validate complete frames and every valid combination of form histories."""

from collections import Counter
from itertools import product
import re

import workload


def bounded(value):
    assert type(value) is int and abs(value) < 2**63


def compact(value):
    text = repr(value)
    assert text.isascii() and len(text) <= 1024 * 1024


def check_job(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and not initial
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    expected = []
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and not changes
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        direct = []
        for item in items:
            bounded(item)
            assert 0 <= item >> 8 < 243 and (item & 255) < 243
            margin = workload.score(item)
            bounded(margin)
            assert -45 <= margin <= 45
            position = workload.post(margin)
            bounded(position)
            assert 0 <= position <= 10
            direct.append(position)
        expected.append(tuple(direct))
    assert 1024 <= total <= 24000
    compact(payload)
    before = repr(payload)
    answers = workload.special(payload)
    assert repr(payload) == before
    assert type(answers) is tuple and len(answers) == len(expected)
    for result, truth in zip(answers, expected):
        assert type(result) is tuple and len(result) == len(truth)
        assert all(type(x) is int for x in result)
        assert result == truth
    compact(answers)
    return answers, tuple(expected)


def describe(seed, name, payload):
    rows = [items for _, items in payload[1]]
    items = [word for row in rows for word in row]
    overlap = aligned = 0
    for before, after in zip(rows, rows[1:]):
        overlap += sum((Counter(before) & Counter(after)).values())
        aligned += sum(x == y for x, y in zip(before, after))
    print(seed, name, "frames", len(rows), "widths", (min(map(len, rows)), max(map(len, rows))),
          "items", len(items), "distinct", len(set(items)), "neighbor_overlap", overlap,
          "same_position", aligned, "different_margins", len(set(map(workload.score, items))))


def examples():
    # Codes 242 and 121 are five wins and five draws. Code 2 wins only
    # the last game. Code 162 wins only the first. Code 1 draws the last.
    examples = (242 << 8, 242, (121 << 8) | 2, 2 << 8, 2, 162 << 8, 1 << 8, 1)
    expected = (10, 0, 5, 7, 3, 5, 6, 4)
    assert tuple(map(workload.score, examples)) == (45, -45, 0, 15, -15, 3, 5, -5)
    job = (), tuple(((), examples * 16) for _ in range(8))
    assert check_job(job)[0] == (expected * 16,) * 8


def exhaustive():
    # Build expected weights by listing five actual outcomes in chronological
    # order, independently of the input decoder and translation table.
    totals = [sum(i * points for i, points in enumerate(games, 1))
              for games in product((0, 1, 3), repeat=5)]
    count = 0
    for start in range(0, 243, 27):
        frames = []
        wanted = []
        for home in range(start, start + 27, 3):
            items, answers = [], []
            for h in range(home, home + 3):
                for a in range(243):
                    item = h * 256 + a
                    difference = totals[h] - totals[a]
                    assert workload.score(item) == difference
                    steps, rem = divmod(abs(difference), 9)
                    steps += int(rem >= 5)
                    answers.append(5 - steps if difference < 0 else 5 + steps)
                    items.append(item)
                    count += 1
            frames.append(((), tuple(items)))
            wanted.append(tuple(answers))
        assert check_job(((), tuple(frames)))[0] == tuple(wanted)
    print("all valid pairs", count)


def main():
    prior = None
    title = workload.label()
    assert type(title) is str and 1 <= len(title) <= 60
    assert re.fullmatch(r"[A-Za-z0-9 -]+", title)
    saved = []
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed) and workload.label() == title
        for name, job in cases.items():
            if prior is not None:
                assert prior[name] != job
            saved.append(check_job(job))
            describe(seed, name, job)
        prior = cases
    examples()
    exhaustive()
    for answers, truth in saved:
        assert answers == truth
    print("PASS")


if __name__ == "__main__":
    main()
