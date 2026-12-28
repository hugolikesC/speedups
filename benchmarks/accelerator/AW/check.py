"""Validate the sheets and compare each position with fresh evaluation."""

import re

import workload


def integer(x):
    return type(x) is int and abs(x) < 2**63


def bounded(value):
    text = repr(value)
    assert text.isascii() and len(text) <= 1024 * 1024


def reference(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and not initial
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    bounded(payload)
    answers = []
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and not changes
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        row = []
        for item in items:
            assert integer(item) and 0 <= item < 2**48
            score = workload.score(item)
            final = workload.post(score)
            assert integer(score) and integer(final)

            # Decode by division and compare against the physical half-second
            # boundary independently of both implementations.
            elapsed, distance = divmod(item, 65536)
            if distance:
                whole, remainder = divmod(elapsed, distance)
                assert score == whole * 1000 + (remainder * 1000) // distance
                assert final == whole + int(remainder * 2 >= distance)
            else:
                assert score == final == 0
            row.append(final)
        answers.append(tuple(row))
    assert 1024 <= total <= 24000
    return tuple(answers)


def verify(payload, saved):
    expected = reference(payload)
    got = workload.special(payload)
    assert type(got) is tuple and len(got) == len(expected)
    bounded(got)
    for row, want in zip(got, expected):
        assert type(row) is tuple and all(integer(v) for v in row)
        assert row == want
    saved.append((got, expected))
    return got


def hand_example(saved):
    # Even and odd distances straddle the same rounding boundary. One
    # crossing is shown twice. Include a start mat with no pace yet.
    raw = ((0, 0), (300499, 1000), (300500, 1000), (300800, 1001),
           (300801, 1001), (901800, 3000), (1204000, 4000), (300500, 1000))
    items = tuple(t * 65536 + d for t, d in raw)
    assert tuple(map(workload.score, items)) == (
        0, 300499, 300500, 300499, 300500, 300600, 301000, 300500)
    expected = (0, 300, 301, 300, 301, 301, 301, 301)
    frames = (((), items * 16), ((), items[::-1] * 16)) * 4
    assert verify(((), frames), saved) == (expected * 16, expected[::-1] * 16) * 4


def mixed(saved):
    # Cold records followed by a recurring sheet and its permutations.
    limit = 2**32 - 1
    distances = (1, 2, 3, 999, 1000, 1001, 65534, 65535)
    frames = []
    for j in range(10):
        row = tuple((limit - 128 * j - i) * 65536 + distances[i % 8]
                    for i in range(128))
        frames.append(((), row))
    for i in range(12):
        frames.append(((), row[i:] + row[:i]))
    verify(((), tuple(frames)), saved)


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    saved = []
    previous = {}
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert all(type(key) is str for key in jobs)
        assert workload.cases(seed) == jobs
        for name, payload in jobs.items():
            got = verify(payload, saved)
            if name in previous:
                old, old_answers = previous[name]
                assert old != payload and old_answers != got
            previous[name] = payload, got
            lengths = [len(items) for _, items in payload[1]]
            distinct = {item for _, items in payload[1] for item in items}
            assert len(set(got)) > 1
            print(seed, name, "frames", len(got), "lengths", min(lengths), max(lengths),
                  "positions", sum(lengths), "distinct readings", len(distinct))
        assert workload.cases(seed) == jobs
    hand_example(saved)
    mixed(saved)
    for answers, expected in saved:
        assert answers == expected
    print("Verified", len(saved), "retained histories")


if __name__ == "__main__":
    main()
