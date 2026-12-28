"""Validate full canvas frames, integer rounding and cold invocations."""

import workload


def bounded(value):
    return type(value) is int and abs(value) < 2 ** 63


def reference(item):
    # Decode as little-endian channels and round the unsigned magnitude.
    alpha, mask, opacity, tip, erase = item.to_bytes(5, "little")
    extent = alpha if erase else 255 - alpha
    whole, remainder = divmod(extent * mask * opacity * tip, 255 ** 3)
    if 2 * remainder > 255 ** 3:
        whole += 1
    # Adjacent positive palette entries have thresholds 9, 26, ..., 247.
    band = sum(whole >= threshold for threshold in range(9, 256, 17))
    return (-whole, -band) if erase else (whole, band)


def verify(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and initial == ()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    assert len(repr(payload).encode("ascii")) <= 1 << 20
    expected = []
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and changes == ()
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        values = []
        for item in items:
            assert bounded(item) and 0 <= item < 2 ** 33
            delta = workload.score(item)
            result = workload.post(delta)
            assert bounded(delta) and -255 <= delta <= 255
            assert bounded(result) and -15 <= result <= 15
            assert (delta, result) == reference(item), (item, delta, result)
            values.append(result)
        expected.append(tuple(values))
    assert 1024 <= total <= 24000
    expected = tuple(expected)
    result = workload.special(payload)
    assert type(result) is tuple and len(result) == len(frames)
    assert len(repr(result).encode("ascii")) <= 1 << 20
    for number, (actual, target) in enumerate(zip(result, expected)):
        assert type(actual) is tuple and all(bounded(v) for v in actual)
        assert actual == target, (number, actual, target)
    return result, expected


def examples():
    # Opaque strokes, no possible change, neutral-band edges, partial opacity
    # and an unrounded magnitude just above 8.5 in either direction.
    items = (0xffffff00, 0x1ffffffff, 0xffffffff, 0x1ffffff00,
             0x08ffff00, 0x09ffff00, 0x108ffffff, 0x109ffffff,
             0x8080ff00, 0x18080ffff, 0xff00ff00, 0xffff0000,
             0xffffff7f, 0x1ffffff80, 0xff80ffee, 0x1ff80ff11)
    scores = (255, -255, 0, 0, 8, 9, -8, -9, 64, -64, 0, 0, 128, -128, 9, -9)
    bands = (15, -15, 0, 0, 0, 1, 0, -1, 4, -4, 0, 0, 8, -8, 1, -1)
    assert tuple(map(workload.score, items)) == scores
    assert tuple(map(workload.post, scores)) == bands

    a = items * 8
    b = a[::-1]
    c = items[8:] * 21
    pause = (a, tuple(list(a)), b, c, a, c, c, a)
    first = (), tuple(((), pixels) for pixels in pause)
    assert workload.special(first)[0] == bands * 8
    yield first

    # All possible signed byte changes, every output band and unequal lengths.
    ramp = tuple((v << 24) | 0xffff00 for v in range(256))
    erase = tuple(x | 0x1000000ff for x in ramp)
    mixed = (ramp, erase, ramp * 8, items[:8], erase[::-1], ramp + erase,
             items * 32, erase + ramp, erase + ramp)
    yield (), tuple(((), pixels) for pixels in mixed)


def recurrence(frames):
    """Count immediate repeats and returns to the last consecutively repeated view."""
    immediate = returns = 0
    held = None
    for (_, previous), (_, current) in zip(frames, frames[1:]):
        if current == previous:
            held = current
            immediate += 1
        elif current == held:
            returns += 1
    return immediate, returns


def main():
    name = workload.label()
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    saved = [verify(case) for case in examples()]
    prior = {}
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        for kind, payload in cases.items():
            result, expected = verify(payload)
            saved.append((result, expected))
            assert len(set(result)) > 1
            if kind in prior:
                old, old_result = prior[kind]
                assert old != payload and old_result != result
            prior[kind] = payload, result
            assert payload == workload.cases(seed)[kind]
            print(seed, kind, "frames", len(result), "items", sum(map(len, result)),
                  "distinct frames", len(set(payload[1])), "repeats and returns",
                  recurrence(payload[1]))
    for result, expected in saved:
        assert result == expected
    print("Complete histories verified", len(saved))


if __name__ == "__main__":
    main()
