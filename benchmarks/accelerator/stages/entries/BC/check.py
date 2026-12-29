"""Check the packed cue format, time groups and stable display keys."""

import application


def check_values(values):
    assert type(values) is tuple
    assert all(type(x) is int and 0 <= x <= 10**15 for x in values)


def check_batch(items):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    actual = application.fast(items)
    check_values(direct)
    check_values(actual)
    # Use the frame rate and the quotient of the packed record independently.
    expected = tuple(divmod(item, 65_536)[0] * 25 // 1000 for item in items)
    assert actual == expected == direct


def hand():
    # The last ID at 39 ms and the first ID at 40 ms straddle frame one.
    records = (65_536_042, 2_621_439, 2_621_440, 65_535, 5_570_577, 0)
    times = (1000, 39, 40, 0, 85, 0)
    frames = (25, 0, 1, 0, 2, 0)
    assert tuple(map(application.prepare, records)) == times
    assert tuple(map(application.finish, times)) == frames
    assert application.fast(records) == frames
    check_batch(records)
    check_batch(())
    check_batch((10**15, 10**15 - 1, 0, 10**15))
    # Exercise both extreme IDs at every millisecond within a complete frame.
    for frame in (0, 1, 10**15 // 2_621_440 - 1):
        rows = tuple((frame * 40 + ms) * 65_536 + cue_id
                     for ms in range(40) for cue_id in (0, 65_535))
        assert application.fast(rows) == (frame,) * 80
        check_batch(rows)


def pool(seed):
    distinct = application.make(seed, 8192, 8192)
    reference = tuple(divmod(x, 65_536)[0] for x in distinct)
    assert len(set(reference)) == 8192
    assert all(0 <= 1000 * i - 60 * (t - reference[0]) < 60
               for i, t in enumerate(reference))
    for n, k in (
        (0, 0), (1, 1), (32, 1), (31, 8), (129, 17), (129, 129),
        (257, 127), (8192, 1), (8192, 127), (8192, 8191), (8192, 8192),
    ):
        items = application.make(seed, n, k)
        check_values(items)
        assert items == application.make(seed, n, k)
        assert len(items) == len(set(items)) == n
        times = tuple(map(application.prepare, items))
        check_values(times)
        assert len(set(times)) == k
        assert all(t == reference[i % k] for i, t in enumerate(times))
        assert all(divmod(item, 65_536) == (t, i)
                   for i, (item, t) in enumerate(zip(items, times)))
        check_batch(items)
        check_batch(items[::-1])
        check_batch(items[1::2] + items[::2])
    return distinct


def main():
    title = application.label()
    assert type(title) is str and title.isascii() and title.isprintable()
    assert 1 <= len(title) <= 60 and "|" not in title
    hand()
    first, second = pool(1), pool(2)
    assert first != second
    mixed = first[:200:3] + second[200:0:-2] + first[20:60]
    check_batch(mixed + mixed[::-1])
    check_batch((second[-1],) * 8192)
    print("Hand cases, residue groups, types, permutations and mixed queues passed")


if __name__ == "__main__":
    main()
