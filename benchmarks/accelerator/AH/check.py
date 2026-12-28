"""Bounded checks for the freight platform offer pipeline."""

import workload as w


def _pack(ready, dwell, end, allowed, lanes):
    # The handwritten cases specify a separate 16-bit calendar per platform.
    board = sum(1 << (3 * slot + lane)
                for lane, calendar in enumerate(lanes)
                for slot in range(16) if calendar & (1 << slot))
    fields = ((allowed * 16 + end - 1) * 16 + ready) * 16 + dwell - 1
    return fields * 8**16 + board


def _reference(item):
    fields, board = divmod(item, 8**16)
    fields, duration_code = divmod(fields, 16)
    fields, ready = divmod(fields, 16)
    allowed, end_code = divmod(fields, 16)
    dwell = duration_code + 1
    end = end_code + 1
    if ready + dwell > end or allowed == 0:
        return 0, 0, None

    rows = []
    for slot in range(end):
        board, occupied = divmod(board, 8)
        if slot >= ready:
            rows.append(allowed & (7 - occupied))

    # Scan each lane independently and compare its first feasible offer.
    offers = []
    for number, bit in enumerate((1, 2, 4), 1):
        run = 0
        for elapsed, available in enumerate(rows, 1):
            run = run + 1 if available & bit else 0
            if run == dwell:
                offers.append((elapsed - dwell, number))
                break
    key = (dwell, sum(row * 8**index for index, row in enumerate(rows)))
    if not offers:
        return 0, 0, key
    wait, number = min(offers)
    half_hours = len(range(0, wait, 2))
    return wait * 4 + number, half_hours * 4 + number, key


def _bounded(value):
    assert type(value) is int and 0 <= value < 2**63


def _tuplerepr(value):
    assert type(value) is tuple
    text = repr(value)
    assert text.isascii() and len(text) <= 2**20
    return text


def _check(name, payload):
    original = _tuplerepr(payload)
    initial, frames = payload
    assert type(initial) is tuple and initial == ()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    expected = []
    distinct, projected = set(), set()
    previous = ()
    changes = repeats = total = 0
    for frame in frames:
        assert type(frame) is tuple
        updates, items = frame
        assert type(updates) is tuple and updates == ()
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        if previous:
            changes += abs(len(items) - len(previous))
            changes += sum(a != b for a, b in zip(previous, items))
            repeats += int(items == previous)
        previous = items
        direct = []
        for item in items:
            _bounded(item)
            distinct.add(item)
            raw, answer, key = _reference(item)
            if key is not None:
                projected.add(key)
            value = w.score(item)
            _bounded(value)
            assert value == raw, (item, value, raw)
            result = w.post(value)
            _bounded(result)
            assert result == answer, (item, result, answer)
            direct.append(result)
        expected.append(tuple(direct))
    expected = tuple(expected)
    assert 1024 <= total <= 24000
    _tuplerepr(expected)
    for _ in range(2):
        actual = w.special(payload)
        _tuplerepr(actual)
        assert actual == expected
        for row in actual:
            assert type(row) is tuple
            for value in row:
                _bounded(value)
        assert repr(payload) == original
    print(name, "items", total, "position changes", changes,
          "whole repeats", repeats, "distinct", len(distinct),
          "distinct searchable windows", len(projected))


def _hand():
    examples = (
        (_pack(2, 2, 8, 3, (28, 4, 0)), 6, 6),
        (_pack(2, 2, 8, 3, (28, 12, 0)), 10, 6),
        (_pack(1, 2, 7, 3, (14, 2, 65535)), 6, 6),
        (_pack(0, 1, 16, 7, (0, 0, 0)), 1, 1),
        (_pack(0, 1, 16, 6, (0, 0, 0)), 2, 2),
        (_pack(0, 2, 16, 3, (32767, 65534, 0)), 0, 0),
        (_pack(0, 16, 16, 7, (1, 0, 0)), 2, 2),
        (_pack(1, 16, 16, 7, (0, 0, 0)), 0, 0),
        (_pack(0, 1, 16, 4, (0, 0, 32767)), 63, 35),
        (0, 0, 0),
        (2**63 - 1, 0, 0),
    )
    for item, raw, final in examples:
        assert _reference(item)[:2] == (raw, final)
        assert w.score(item) == raw and w.post(raw) == final
    items = tuple(item for item, _, _ in examples) * 12
    answers = tuple(final for _, _, final in examples) * 12
    assert w.special(((), (((), items),) * 8)) == (answers,) * 8


def _boundaries():
    # Every combination of arrival, dwell and deadline. Vary eligibility,
    # endpoints, lane continuity, batch length, duplication and order.
    patterns = ((0, 0, 0), (1, 2, 4), (65535, 32768, 32),
                (43690, 21845, 65535), (24, 384, 6144))
    all_items = tuple(
        _pack(r, d, e, (r + 3*d + 5*e) % 8, patterns[(2*r + d + e) % 5])
        for r in range(16) for d in range(1, 17) for e in range(1, 17)
    )
    rows = [all_items[i:i + 300] for i in range(0, len(all_items), 300)]
    rows.extend((rows[-1], rows[0][::-1], rows[0][:8] * 2))
    return (), tuple(((), row) for row in rows)


def main():
    label = w.label()
    assert type(label) is str and 1 <= len(label) <= 60 and label.isascii()
    assert all(c.isalnum() or c in " -" for c in label)
    _hand()
    _check("boundaries", _boundaries())
    old = None
    for seed in (1, 2):
        streams = w.cases(seed)
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert streams == w.cases(seed)
        assert streams["ordinary"] != streams["adverse"]
        for kind, payload in streams.items():
            if old is not None:
                assert payload != old[kind]
            _check((seed, kind), payload)
        assert w.label() == label and streams == w.cases(seed)
        old = streams
    print("All checks passed")


if __name__ == "__main__":
    main()
