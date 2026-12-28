"""Check marker generation, timecode boundaries and ordered batch results."""

import application


def check_batch(items):
    expected = tuple(map(application.convert, items))
    result = application.fast(items)
    assert type(result) is tuple and result == expected
    for sample, code, ref in zip(items, result, expected):
        assert type(code) is str and type(ref) is str and len(code) == 11
        assert code[2] == code[5] == ":" and code[8] == ";"
        hour, minute, second, number = map(int, (code[:2], code[3:5],
                                                code[6:8], code[9:]))
        assert 0 <= hour < 24 and 0 <= minute < 60
        assert 0 <= second < 60 and 0 <= number < 30
        assert not (minute % 10 and second == 0 and number < 2)

        # Decode by counting full and shortened minutes, then verify that the
        # sample lies between this frame's exact start and the next start.
        minutes = 60 * hour + minute
        full = (minutes + 9) // 10
        frame = full * 1800 + (minutes - full) * 1798
        frame += second * 30 + number - (2 if minute % 10 else 0)
        phase = (sample * 30_000) % (2_589_408 * 1001 * 48_000)
        assert frame * 1001 * 48_000 <= phase < (frame + 1) * 1001 * 48_000


def boundaries():
    hand = (
        (0, "00:00:00;00"), (1601, "00:00:00;00"), (1602, "00:00:00;01"),
        (48_047, "00:00:00;29"), (48_048, "00:00:01;00"),
        (2_882_879, "00:00:59;29"), (2_882_880, "00:01:00;02"),
        (5_762_557, "00:02:00;02"),
        (28_799_971, "00:09:59;29"), (28_799_972, "00:10:00;00"),
        (172_799_828, "01:00:00;00"),
        (4_147_195_852, "23:59:59;29"), (4_147_195_853, "00:00:00;00"),
    )
    for sample, text in hand:
        assert application.convert(sample) == text
    samples, answers = zip(*hand)
    assert application.fast(samples) == answers
    check_batch(samples + tuple(range(20)) + (10**12,) + samples[::-1])

    # Walk a full day of timecode minutes, including the rollover.
    edges = []
    frame = 0
    for minute in range(1441):
        start = (frame * 48_000 * 1001 + 29_999) // 30_000
        if start:
            edges.append(start - 1)
        edges.append(start)
        frame += 1798 if minute % 10 else 1800
    check_batch(tuple(edges))


def generated(seed, n):
    items = application.unique(seed, n)
    assert type(items) is tuple and len(items) == len(set(items)) == n
    assert all(type(x) is int and 0 <= x <= 10**12 for x in items)
    assert application.unique(seed, n) == items
    check_batch(items)
    return items


def main():
    name = application.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert name.isascii() and name.isprintable() and "|" not in name
    boundaries()
    for n in (0, 1, 7, 15, 16, 63, 8192):
        a, b = generated(1, n), generated(2, n)
        if n:
            assert a != b
        check_batch(a[1::2] + a[::2][::-1])
        check_batch(b[:48] + a[:19] + b[:48][::-1] + a[:19])
    check_batch((a[3],) * 200)
    check_batch((b[0], a[0]) * 80)
    print("Marker checks passed.")


if __name__ == "__main__":
    main()
