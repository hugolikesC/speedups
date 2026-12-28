"""Verify raw counter readings, all frame results and the sensor domain."""

import re

import workload


def _plain_int(value):
    assert type(value) is int and abs(value) < 2**63


def _bounded_repr(value):
    text = repr(value)
    assert text.isascii() and len(text) <= 1024 * 1024
    return text


def _fresh(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and initial == ()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    count = 0
    answers = []
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and changes == ()
        assert type(items) is tuple and 8 <= len(items) <= 2048
        count += len(items)
        row = []
        for item in items:
            _plain_int(item)
            assert 0 <= item < 32768
            packets = workload.score(item)
            _plain_int(packets)
            sleeves = workload.post(packets)
            _plain_int(sleeves)
            assert 0 <= sleeves <= 4
            row.append(sleeves)
        answers.append(tuple(row))
    assert 1024 <= count <= 24000
    return tuple(answers)


def _exact(result, expected):
    assert type(result) is tuple and len(result) == len(expected)
    for j, (got, want) in enumerate(zip(result, expected)):
        assert type(got) is tuple and len(got) == len(want)
        for value in got:
            _plain_int(value)
        assert got == want, ("frame", j)


def _check(payload, saved):
    expected = _fresh(payload)
    before = _bounded_repr(payload)
    result = workload.special(payload)
    assert repr(payload) == before
    _bounded_repr(result)
    _exact(result, expected)
    saved.append((result, expected))
    return result


def _edges(saved):
    # Tare 64, unit 40. Then tare 82, unit 55 to test odd packet masses.
    readings = (0, 64, 83, 84, 323, 324, 563, 564, 803, 804, 1024, 4095,
                4096 + 109, 4096 + 110, 84, 803)
    counts = (0, 0, 0, 1, 6, 7, 12, 13, 18, 19, 24, 101, 0, 1, 1, 18)
    sleeves = (4, 4, 4, 3, 3, 2, 2, 1, 1, 0, 0, 0, 4, 3, 3, 1)
    assert tuple(map(workload.score, readings)) == counts
    assert tuple(map(workload.post, counts)) == sleeves
    frames = tuple(((), (readings[j:] + readings[:j]) * 8)
                   for j in (0, 0, 1, 3, 5, 14, 1, 0))
    assert _check(((), frames), saved)[0] == sleeves * 8

    # Split the entire 15-bit word space across two legal jobs.
    for base in (0, 16384):
        frames = tuple(((), tuple(range(i, i + 2048)))
                       for i in range(base, base + 16384, 2048))
        _check(((), frames), saved)


def main():
    name = workload.label()
    assert type(name) is str and 1 <= len(name) <= 60
    assert re.fullmatch(r"[a-zA-Z0-9 -]+", name)
    saved = []
    previous = {}
    _edges(saved)
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        assert cases["ordinary"] != cases["adverse"]
        for kind, payload in cases.items():
            result = _check(payload, saved)
            frames = payload[1]
            items = [i for _, row in frames for i in row]
            repeated = sum(a == b for a, b in zip(frames, frames[1:]))
            if kind in previous:
                prior, replies = previous[kind]
                assert prior != payload and replies != result
            previous[kind] = payload, result
            print(seed, kind, "frames", len(frames), "items", len(items),
                  "distinct words", len(set(items)), "packet counts",
                  len(set(map(workload.score, items))), "consecutive repeats", repeated)
    for got, want in saved:
        _exact(got, want)
    print("hand example, all 32768 words and retained replies passed")


if __name__ == "__main__":
    main()
