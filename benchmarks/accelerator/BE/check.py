"""Contract, exact ranking, wrapping and cache invalidation checks."""

from itertools import combinations, product
import re

import workload as w


def integer(value):
    assert type(value) is int and abs(value) < 2**63


def pairs(seq):
    assert type(seq) is tuple
    result = {}
    for pair in seq:
        assert type(pair) is tuple and len(pair) == 2
        field, value = pair
        assert type(field) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", field)
        assert field not in result
        integer(value)
        result[field] = value
    return result


def bounded_repr(obj):
    text = repr(obj)
    assert text.isascii() and len(text) <= 2**20
    return text


def pack(blocks, slot=0):
    return slot + sum(width << (4 + 8 * idx) for idx, width in enumerate(blocks))


def brute_width(blocks, rows):
    # Enumerate every legal placement of the line breaks.
    best = None
    for cuts in combinations(range(1, len(blocks)), rows - 1):
        edges = (0, *cuts, len(blocks))
        width = max(sum(blocks[a:b]) + (b - a - 1) * 15
                    for a, b in zip(edges, edges[1:]))
        if best is None or width < best:
            best = width
    return best


def verify_wrap():
    for rows in (2, 3):
        fields = {"strip_6": 300, "rows_6": rows}
        for blocks in product((1, 85, 255), repeat=5):
            got = w.score(pack(blocks, 6), fields.__getitem__)
            assert got == brute_width(blocks, rows) - 300, (rows, blocks, got)
    for raw in (-20, -1, 0, 1, 19, 20, 21, 40, 41):
        assert w.post(raw) == (max(0, raw) + 19) // 20


def verify(payload):
    before = bounded_repr(payload)
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    fields = pairs(initial)
    assert 1 <= len(fields) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    size = w.k()
    assert type(size) is int and 1 <= size <= 256
    expected = []
    previous = ()
    volume = changed = ties = 0
    distinct = set()
    measurements = set()
    full_admission = True
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        updates = pairs(changes)
        assert updates.keys() <= fields.keys()
        fields.update(updates)
        assert type(items) is tuple and max(size, 8) <= len(items) <= 2048
        volume += len(items)
        if previous:
            changed += abs(len(items) - len(previous))
            changed += sum(a != b for a, b in zip(items, previous))
        previous = items
        values = []
        prior_count = len(measurements)
        for item in items:
            integer(item)
            assert 0 < item < 2**44
            blocks = tuple((item >> (4 + 8 * i)) & 255 for i in range(5))
            assert all(blocks)
            die = item & 7
            rows = fields[f"rows_{die}"]
            available = fields[f"strip_{die}"]
            assert rows in (2, 3) and available > 0
            if item & 8:
                logo = fields[f"logo_{die}"]
                assert 0 <= logo <= available
                available -= logo
            raw = w.score(item, fields.__getitem__)
            integer(raw)
            if (item >> 4, rows) not in measurements:
                assert raw == brute_width(blocks, rows) - available
                measurements.add((item >> 4, rows))
            value = w.post(raw)
            integer(value)
            assert value == (max(0, raw) + 19) // 20
            values.append(value)
            distinct.add(item)
        if 4 * (len(measurements) - prior_count) > 3 * len(items):
            full_admission = False
        order = sorted(range(len(items)), key=values.__getitem__, reverse=True)
        if len(order) > size and values[order[size - 1]] == values[order[size]]:
            ties += 1
        expected.append(tuple(order[:size]))
    assert 1024 <= volume <= 24000
    got = w.special(payload)
    assert type(got) is tuple and len(got) == len(frames)
    for idx, answer in enumerate(got):
        assert type(answer) is tuple and len(answer) == size
        assert all(type(i) is int for i in answer)
        assert answer == expected[idx], (idx, answer, expected[idx])
    bounded_repr(got)
    assert before == repr(payload)
    assert w.special(payload) == got
    return got, (volume, len(distinct), len(measurements), changed, ties, full_admission)


def hand_check():
    # At two rows the three equally spaced blocks on the longer line
    # occupy 330, 480 or 477 units. The last two tie after rounding.
    a = pack((100,) * 5)
    b = a | 8
    c = pack((150,) * 5)
    d = pack((149,) * 5)
    e = a | 9
    initial = (("strip_0", 330), ("rows_0", 2), ("logo_0", 90),
               ("strip_1", 300), ("rows_1", 3), ("logo_1", 150))
    items = (a, b, c, d, b, a, e, c, a, a, e) + (a,) * 117
    rev = items[::-1]
    frames = (((), items),
              ((("rows_0", 3),), items),
              ((("logo_0", 150),), items),
              ((("strip_0", 390), ("logo_0", 210)), rev),
              ((("logo_1", 60),), rev),
              ((("logo_0", 150),), rev),
              ((("rows_0", 2), ("strip_0", 330), ("logo_0", 90),
                ("logo_1", 150)), rev),
              ((), items))
    first = (2, 3, 7, 1, 4, 6, 10, 0, 5, 8, 9, 11)
    answers, _ = verify((initial, frames))
    assert answers == (first,
                       (6, 10, 0, 1, 2, 3, 4, 5, 7, 8, 9, 11),
                       (6, 10, 1, 4, 0, 2, 3, 5, 7, 8, 9, 11),
                       (117, 121, 123, 126, 0, 1, 2, 3, 4, 5, 6, 7),
                       (123, 126, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
                       tuple(range(12)),
                       (120, 124, 125, 123, 126, 117, 121, 0, 1, 2, 3, 4),
                       first)


def check_reuse_after_turnover():
    # New text, then the same manifest with a repeated prefix and changing
    # strip sizes. The die has no logo setting because no label uses it.
    initial = (("strip_7", 600), ("rows_7", 2))
    old = tuple(pack((i, 1, 20, 45, 255), 7) for i in range(1, 129))
    new = tuple(pack((255, 135, i, 1, 167), 7) for i in range(128, 0, -1))
    repeat = new[:1] * 32 + new[32:]
    frames = (((), old), ((("strip_7", 265),), new), ((), repeat),
              ((("strip_7", 330),), repeat), ((), new),
              ((("rows_7", 3),), old), ((), old[::-1]),
              ((("strip_7", 1),), old), ((), new), ((), new[:12]))
    answers, _ = verify((initial, frames))
    assert answers[0] == tuple(range(12))


def main():
    name = w.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    assert type(w.k()) is int and w.k() == 12
    verify_wrap()
    hand_check()
    check_reuse_after_turnover()
    prior = {}
    saved = []
    print("seed stream items unique-tickets text-row-pairs changed-slots cutoff-ties full-admission-certified")
    for seed in (1, 2):
        streams = w.cases(seed)
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert all(type(key) is str for key in streams)
        assert streams == w.cases(seed)
        assert streams["ordinary"] != streams["adverse"]
        for key, payload in streams.items():
            if key in prior:
                assert prior[key][0] != payload[0] and prior[key][1] != payload[1]
            got, counts = verify(payload)
            saved.append((got, repr(got)))
            print(seed, key, *counts)
            assert w.label() == name and w.k() == 12
        prior = streams
    assert all(repr(got) == old for got, old in saved)
    print("PASS stable ranking, hand answers, wrapping, types and budgets")


if __name__ == "__main__":
    main()
