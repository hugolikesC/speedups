"""Run the public interface and arithmetic checks with python3 -B check.py."""

import re

import workload as w


def _bounded(value):
    assert type(value) is int and abs(value) < 2**63


def _size(value):
    assert len(repr(value).encode("ascii")) <= 2**20


def _checked(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and initial == ()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    _size(payload)
    expected = []
    seen, groups = set(), set()
    prior = None
    equal_rows = 0
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and changes == ()
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        row, keys = [], []
        for ticket in items:
            _bounded(ticket)
            copies, page_index = divmod(ticket, 4096)
            assert 1 <= copies <= 65535
            forms = -(-(page_index + 1) // 16)
            sheets = w.score(ticket)
            _bounded(sheets)
            assert sheets == (copies + 32) * forms - (-(copies * forms) // 40)
            answer = w.post(sheets)
            _bounded(answer)
            assert answer == -(-sheets // 500)
            row.append(answer)
            seen.add(ticket)
            keys.append((copies, forms))
        expected.append(tuple(row))
        groups.update(keys)
        if keys == prior:
            equal_rows += 1
        prior = keys
    assert 1024 <= total <= 24000
    actual = w.special(payload)
    assert type(actual) is tuple and len(actual) == len(frames)
    _size(actual)
    for i, row in enumerate(actual):
        assert type(row) is tuple and row == expected[i], i
        for value in row:
            _bounded(value)
    return total, len(seen), len(groups), equal_rows


def _example():
    # At 456 copies one form needs 456 + 32 + 12 = 500 sheets.
    # At 457 copies it needs a second ream. Two forms pool their waste.
    jobs = ((1, 456), (16, 456), (17, 456), (17, 457),
            (1, 457), (33, 100), (16, 40), (1, 456))
    tickets = tuple(c * 4096 + p - 1 for p, c in jobs)
    sheets = (500, 500, 999, 1001, 501, 404, 73, 500)
    reams = (1, 1, 2, 3, 2, 1, 1, 1)
    assert tuple(map(w.score, tickets)) == sheets
    assert tuple(map(w.post, sheets)) == reams
    payload = ((), (((), tickets * 16),) * 8)
    assert w.special(payload) == (reams * 16,) * 8
    _checked(payload)


def _boundaries():
    # Every page count, including the last partially filled signature
    # and the maximum quantity. All 16 original rows have identical keys.
    quantities = (1, 39, 40, 41, 456, 457, 65535)
    starts = tuple(4096 * quantities[i % len(quantities)] + 16 * i for i in range(255))
    starts += (4096 * 65535 + 16 * 255,)
    rows = [tuple(x + offset for x in starts) for offset in range(16)]
    old = rows[-1]
    # Cross the signature boundary everywhere except at the three probes.
    changed = tuple(x if i in (0, 128, 255) else x + 1 for i, x in enumerate(old))
    assert tuple(map(w.post, map(w.score, changed))) != tuple(map(w.post, map(w.score, old)))
    rev = changed[::-1]
    rows.extend((changed, rev, rev, old[1:], starts * 8, starts[:8], starts, old))
    _checked(((), tuple(((), row) for row in rows)))


def main():
    name = w.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    first, second = w.cases(1), w.cases(2)
    for seed, cases in ((1, first), (2, second)):
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert all(type(key) is str for key in cases)
        for kind, payload in cases.items():
            stats = _checked(payload)
            print(seed, kind, "tickets, distinct tickets, distinct form keys,"
                  " adjacent equal key rows", *stats)
        assert cases == w.cases(seed)
    assert all(first[key] != second[key] for key in first)
    _example()
    _boundaries()
    assert w.label() == name and w.cases(1) == first
    print("All publication and print-run checks passed.")


if __name__ == "__main__":
    main()
