"""Type-sensitive comparisons with an independent stable full sort."""

from workload import cases, special


LIMIT = 10**12


def verify(initial, k, batches):
    assert type(initial) is tuple and 256 <= len(initial) <= 8192
    assert type(k) is int and 1 <= k <= len(initial)
    assert all(type(v) is int and -LIMIT <= v <= LIMIT for v in initial)
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert sum(map(len, batches)) <= 60000
    assert len(initial) * len(batches) <= 240000 and k * len(batches) <= 80000
    for batch in batches:
        assert type(batch) is tuple
        assert len({i for i, _ in batch}) == len(batch)
        for pair in batch:
            assert type(pair) is tuple
            i, value = pair
            assert type(i) is int and 0 <= i < len(initial)
            assert type(value) is int and -LIMIT <= value <= LIMIT

    # Run two independent score histories in opposite orders, interleaved.
    first = special(initial, k)
    second = special(initial, k)
    left, right = list(initial), list(initial)
    saved = []

    def step(engine, scores, batch):
        for i, replacement in batch:
            scores[i] = replacement
        ordered = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        expected = tuple(ordered[:k])
        got = engine.apply(batch)
        assert type(got) is tuple and all(type(i) is int for i in got)
        assert got == expected, (batch, got, expected)
        saved.append((got, expected))

    for a, b in zip(batches, reversed(batches)):
        step(first, left, a)
        step(second, right, b[::-1])
    del first, second
    assert all(got == expected for got, expected in saved)


def generated(seed):
    job = cases(seed)
    assert type(job) is dict and len(job) == 1
    label, payload = next(iter(job.items()))
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 60
    assert all(ch.isalnum() or ch in " -" for ch in label)
    assert type(payload) is tuple and len(payload) == 3
    initial, k, batches = payload
    verify(initial, k, batches)
    assert job == cases(seed)
    assert k == 144 and len(batches) == 48
    scores = list(initial)
    opening = daytime = closing = decreases = 0
    for offset in range(0, len(batches), 12):
        day = batches[offset:offset + 12]
        assert day[2] == ()
        early = sum(map(len, day[:2]))
        light = sum(map(len, day[2:10]))
        late = sum(map(len, day[10:]))
        assert early > light and late > light > 0
        opening += early
        daytime += light
        closing += late
        seen = set()
        for batch in day:
            for i, score in batch:
                assert i not in seen and scores[i] != score
                seen.add(i)
                decreases += score < scores[i]
                scores[i] = score
    assert decreases > 0
    print(seed, "players", len(initial), "opening/daytime/closing updates",
          opening, daytime, closing, "decreases", decreases)
    return label, payload


def main():
    name, a = generated(1)
    other, b = generated(2)
    assert name == other and a[0] != b[0] and a[2] != b[2]

    # Smaller IDs enter a tied cutoff after a leader drops out.
    tied = (0,) * 256
    edits = ((), ((255, 0),), ((1, -1), (4, 0)), ((1, 0), (254, 0)),
             ((0, -LIMIT), (7, LIMIT)), ((7, 0), (0, 0)), (), ())
    for k in (1, 4, 255, 256):
        verify(tied, k, edits)

    # Edits below the old cutoff must survive a later change to that cutoff.
    verify((10, 9, 8) + (0,) * 253, 2,
           ((), ((2, -1), (21, 8)), (), ((0, -2), (1, -3)), ((2, 8),)))
    large = tuple(range(-4096, 4096))
    replacements = tuple((i, LIMIT if i % 2 else -LIMIT) for i in reversed(range(len(large))))
    all_equal = tuple((i, -LIMIT) for i in range(len(large)))
    for k in (1, 144, len(large)):
        verify(large, k, (replacements, (), all_equal, ((8191, LIMIT),), (), ()))
    print("Full-sort comparisons and retained replies passed.")


if __name__ == "__main__":
    main()
