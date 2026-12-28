"""Compare complete ordered service reservations to fresh per-item evaluations."""

from re import fullmatch

from workload import cases, label, post, score, special


def _integer(value):
    assert type(value) is int and abs(value) < 2**63


def _validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and not initial
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and not changes
        assert type(items) is tuple and 8 <= len(items) <= 2048
        for item in items:
            _integer(item)
            assert 0 <= item < 28800
        total += len(items)
    assert 1024 <= total <= 24000
    assert len(repr(payload).encode("ascii")) <= 2**20
    return total


def _direct(payload):
    answers = []
    for _, items in payload[1]:
        row = []
        for item in items:
            value = score(item)
            _integer(value)
            slots = post(value)
            _integer(slots)
            row.append(slots)
        answers.append(tuple(row))
    return tuple(answers)


def _exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for observed, reference in zip(actual, expected):
        assert type(observed) is tuple and len(observed) == len(reference)
        for value in observed:
            _integer(value)
        assert observed == reference
    assert len(repr(actual).encode("ascii")) <= 2**20


def _verify(payload):
    _validate(payload)
    before = repr(payload)
    expected = _direct(payload)
    actual = special(payload)
    _exact(actual, expected)
    assert before == repr(payload)
    return actual, expected


def _examples():
    # Includes duplicates, both crane types and an exact five-second boundary.
    items = (0, 1, 14, 2280, 19220, 19222, 28799, 0)
    scores = (104, 104, 156, 484, 300, 316, 1084, 104)
    slots = (3, 3, 4, 10, 6, 7, 22, 3)
    assert tuple(map(score, items)) == scores
    assert tuple(map(post, scores)) == slots
    assert (post(299), post(300), post(301)) == (6, 6, 7)
    # Different panels with the same first bin, repeated after a carton panel.
    other = (items[0], *reversed(items[1:]))
    panels = (items, items[::-1], other, items[4:] + items[:4], other, items, items, items)
    frames = tuple(((), panel) for panel in panels) + (((), items * 256),)
    got, _ = _verify(((), frames))
    assert got[0] == slots and got[-1] == slots * 256

    # Cover every legal address in two bounded inputs. Alternate faces and
    # reverse the second stream to verify slot order across equipment classes.
    for face in (0, 1):
        domain = tuple(range(face, 28800, 2))
        if face:
            domain = domain[::-1]
        frames = tuple(((), domain[i:i+900]) for i in range(0, len(domain), 900))
        _verify(((), frames))


def main():
    title = label()
    assert type(title) is str and fullmatch(r"[a-zA-Z0-9 -]{1,60}", title)
    first, second = cases(1), cases(2)
    saved = []
    for seed, suite in ((1, first), (2, second)):
        assert type(suite) is dict and tuple(suite) == ("ordinary", "adverse")
        assert all(type(key) is str for key in suite)
        assert suite == cases(seed) and label() == title
        for name, payload in suite.items():
            assert first[name] != second[name]
            saved.append(_verify(payload))
            panels = [items for _, items in payload[1]]
            bins = {item for items in panels for item in items}
            print(seed, name, len(panels), "frames,", sum(map(len, panels)),
                  "picks,", len(bins), "bins,", len(set(panels)), "distinct frames,",
                  len({post(score(i)) for i in bins}), "reservation sizes")
    _examples()
    for actual, expected in saved:
        _exact(actual, expected)
    print("ok, hand example and all 28800 addresses")


if __name__ == "__main__":
    main()
