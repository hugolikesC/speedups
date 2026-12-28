"""Check every job, slot boundary and saved frame without a shared cache."""

import re

import workload


def _integer(x):
    assert type(x) is int and abs(x) < (1 << 63)


def _direct(payload):
    initial, frames = payload
    assert type(initial) is tuple and initial == ()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    answers = []
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and changes == ()
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        minutes = []
        for item in items:
            _integer(item)
            assert 0 <= item < 2**21
            seconds = workload.score(item)
            _integer(seconds)
            result = workload.post(seconds)
            _integer(result)
            assert 0 < seconds <= 60 * result < seconds + 300 and result % 5 == 0
            minutes.append(result)
        answers.append(tuple(minutes))
    assert 1024 <= total <= 24000
    return tuple(answers)


def _check(payload):
    assert type(payload) is tuple and len(payload) == 2
    before = repr(payload)
    assert len(before.encode("ascii")) <= 2**20
    expected = _direct(payload)
    actual = workload.special(payload)
    assert repr(payload) == before
    assert type(actual) is tuple and len(actual) == len(expected)
    assert len(repr(actual).encode("ascii")) <= 2**20
    for f, (row, target) in enumerate(zip(actual, expected)):
        assert type(row) is tuple and len(row) == len(target)
        for j, (value, minutes) in enumerate(zip(row, target)):
            _integer(value)
            assert value == minutes, (f, j, payload[1][f][1][j], value, minutes)
    return actual, expected


def _hands():
    # First three tickets use a single mono page. The next two are
    # five-page duplex sets crossing the finishing limit of 40 copies.
    tickets = (0, 357, 358, 1314855, 1314856, 591971, 921666, 2097151)
    seconds = (32, 300, 301, 277, 307, 554, 785, 80286)
    minutes = (5, 5, 10, 5, 10, 10, 15, 1340)
    assert tuple(map(workload.score, tickets)) == seconds
    assert tuple(map(workload.post, seconds)) == minutes
    frames = tuple(((), (tickets[i:] + tickets[:i]) * 16) for i in range(8))
    actual, expected = _check(((), frames))
    assert actual == tuple((minutes[i:] + minutes[:i]) * 16 for i in range(8))
    return actual, expected


def _profiles():
    # All setup codes, including both sides of each first full tray.
    groups = [[] for _ in range(8)]
    for recipe in range(2048):
        pages = recipe % 64 + 1
        sheets = -(-pages // 2) if recipe & 256 else pages
        tray = (500, 350, 200, 400)[recipe // 64 % 4]
        full = tray // sheets
        if recipe >= 1024:
            full = min(full, 40)
        for group, copies in zip(groups, (1, full, full + 1, 40, 41, 511, 1023, 1024)):
            group.append(1024 * recipe + copies - 1)
    return _check(((), tuple(((), tuple(group)) for group in groups)))


def _changeover():
    # Two cold lists, a recurrence, a very short list and a busy prefix
    # followed by familiar jobs exercise both ticket admission paths.
    first = tuple(range(192))
    second = tuple(range(192, 384))
    mixed = tuple(range(384, 400)) + first
    lists = (first, second, second, second, first[:8], mixed, first, second[::-1])
    return _check(((), tuple(((), items) for items in lists)))


def _describe(seed, name, frames):
    seen = set()
    previous = set()
    total = revisits = 0
    for _, items in frames:
        total += len(items)
        revisits += sum(item in seen and item not in previous for item in items)
        previous = set(items)
        seen.update(previous)
    print(seed, name, "frames", len(frames), "jobs", total, "tickets", len(seen),
          "setups", len({item >> 10 for item in seen}), "returning jobs", revisits)


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    saved = [_hands(), _changeover()]
    previous = {}
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert workload.cases(seed) == cases and workload.label() == label
        for name, payload in cases.items():
            assert payload != previous.get(name)
            previous[name] = payload
            saved.append(_check(payload))
            _describe(seed, name, payload[1])
        assert workload.cases(seed) == cases
    saved.append(_profiles())
    for actual, expected in saved:
        assert actual == expected
    print("All direct, type, budget, hand, profile and retained-frame checks passed.")


if __name__ == "__main__":
    main()
