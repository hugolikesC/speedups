"""Check the queue contract, including every supported cabinet specification."""

from operator import itemgetter

import workload as w


def _integer(x):
    assert type(x) is int and -(1 << 63) < x < 1 << 63
    return x


def _representation(x):
    text = repr(x)
    assert text.isascii() and len(text) <= 1 << 20
    return text


def _exercise(payload):
    before = _representation(payload)
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and not initial
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    expected = []
    count = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and not changes
        assert type(items) is tuple and 8 <= len(items) <= 2048
        count += len(items)
        values = []
        for item in items:
            assert 0 <= _integer(item) < 16384
            seconds = _integer(w.score(item))
            values.append(_integer(w.post(seconds)))
        expected.append(tuple(values))
    assert 1024 <= count <= 24000

    answers = w.special(payload)
    assert type(answers) is tuple and len(answers) == len(frames)
    for got, want in zip(answers, expected):
        assert type(got) is tuple and got == want
        for value in got:
            _integer(value)
    _representation(answers)
    assert w.special(payload) == answers
    assert _representation(payload) == before
    return answers


def _hand_check():
    items = (0, 1, 8, 32, 1920, 2048, 16383, 0)
    seconds = (555, 630, 975, 765, 600, 615, 3135, 555)
    slots = (2, 3, 4, 3, 2, 3, 11, 2)
    assert tuple(map(w.score, items)) == seconds
    assert tuple(map(w.post, seconds)) == slots
    # Repeat this small example to reach the minimum complete job size.
    job = ((), (((), items * 16), ((), items[::-1] * 16)) * 4)
    assert _exercise(job) == (slots * 16, slots[::-1] * 16) * 4
    assert tuple(map(w.post, (0, 1, 299, 300, 301))) == (0, 1, 1, 1, 2)


def _seconds(code):
    # Independent unpacking and rates expressed directly in seconds.
    shell, fittings = divmod(code, 128)
    h, b = divmod(shell, 32)
    doors, rest = divmod(fittings, 32)
    drawers, shelves = divmod(rest, 8)
    width, height = 400 + 25 * b, 720 + 360 * h
    runs, tail = divmod(2 * (width + height), 250)
    total = 420 + 15 * (runs + int(tail != 0))
    if width >= 900:
        total += 120
    if height >= 1440:
        total += 90
    if drawers:
        total += 60 + 360 * drawers
    return total + 75 * shelves + (0, 210, 360, 480)[doors]


def _all_codes():
    frames = tuple(((), tuple(range(i, i + 2048))) for i in range(0, 16384, 2048))
    result = _exercise(((), frames))
    for (_, items), reply in zip(frames, result):
        for code, slots in zip(items, reply):
            seconds = _seconds(code)
            assert w.score(code) == seconds
            assert slots == -(-seconds // 300)
    distinct = len({_seconds(i * 128) for i in range(128)})
    print(f"All 16384 codes passed with {distinct} distinct shell times")


class _Completed(dict):
    """Generic gather for an opaque pair of pure functions on an integer."""

    def __init__(self):
        super().__init__()
        self.calls = 0

    def __missing__(self, key):
        self.calls += 1
        self[key] = value = w.post(w.score(key))
        return value


def main():
    label = w.label()
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 60
    assert all(c.isalnum() or c in " -" for c in label) and label == w.label()
    _hand_check()
    _all_codes()
    one, two = w.cases(1), w.cases(2)
    for seed, streams in ((1, one), (2, two)):
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert all(type(name) is str for name in streams)
        assert streams == w.cases(seed)
        for name, payload in streams.items():
            expected = _exercise(payload)
            cache = _Completed()
            gathered = tuple(itemgetter(*items)(cache) for _, items in payload[1])
            assert gathered == expected
            queues = [items for _, items in payload[1]]
            count = sum(map(len, queues))
            unique = len({item for items in queues for item in items})
            assert len(cache) == cache.calls == unique
            if name == "ordinary":
                for old, new in zip(queues, queues[1:]):
                    changes = sum(a != b for a, b in zip(old, new))
                    assert changes + abs(len(old) - len(new)) <= 9
            print(f"Seed {seed} {name} passed for {count} positions and {unique} distinct codes")
    for name in one:
        assert one[name] != two[name]


if __name__ == "__main__":
    main()
