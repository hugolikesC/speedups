"""Run independent frame-by-frame checks with Python 3.10 or newer."""
from itertools import product
from random import Random
from re import fullmatch

import workload as w


def _integer(x):
    return type(x) is int and abs(x) < 2**63


def _pairs(pairs):
    assert type(pairs) is tuple
    result = {}
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and fullmatch(r"[A-Za-z0-9_]{1,32}", name)
        assert name not in result and _integer(value)
        assert fullmatch(r"[A-P]_(open|roof|awning)", name)
        assert 0 <= value <= (1 if name.endswith("_awning") else 100)
        result[name] = value
    return result


def _bounds(x):
    text = repr(x)
    assert text.isascii() and len(text) <= 2**20
    return text


def _check(payload, ordinary=False):
    before = _bounds(payload)
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    fields = _pairs(initial)
    assert 1 <= len(fields) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    count = w.k()
    assert type(count) is int and 1 <= count <= 256
    expected = []
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        patch = _pairs(changes)
        assert patch.keys() <= fields.keys()
        fields.update(patch)
        assert type(items) is tuple and max(8, count) <= len(items) <= 2048
        total += len(items)
        levels = []
        for item in items:
            assert _integer(item) and 0 <= item < 64
            raw = w.score(item, fields.__getitem__)
            assert _integer(raw) and 0 <= raw <= 200
            level = w.post(raw)
            assert _integer(level) and 0 <= level <= 4
            levels.append(level)
        if ordinary:
            assert len(changes) <= 2 and len(items) == 192
            assert levels.count(4) >= 9
        order = sorted(range(len(items)), key=lambda i: (-levels[i], i))
        expected.append(tuple(order[:count]))
    assert 1024 <= total <= 24000

    answers = w.special(payload)
    assert type(answers) is tuple and len(answers) == len(frames)
    for result, (_, items) in zip(answers, frames):
        assert type(result) is tuple and len(result) == count
        assert all(_integer(p) and 0 <= p < len(items) for p in result)
        assert len(set(result)) == count
    assert answers == tuple(expected)
    _bounds(answers)
    assert _bounds(payload) == before
    return answers


def _hand_example():
    initial = (("A_open", 90), ("A_roof", 20), ("A_awning", 0),
               ("B_open", 65), ("B_roof", 12), ("B_awning", 1))
    front = (3, 4, 1, 0, 2, 3, 5, 4, 7, 0, 6, 2)
    tail = (6,) * 116
    row = front + tail
    frames = (((), row), ((("A_awning", 1),), row), ((("B_roof", 13),), row),
              ((("B_awning", 0),), row), ((("A_open", 87), ("A_awning", 0)), row),
              ((("A_open", 88),), row), ((("A_open", 90),), row), ((), tail + front))
    assert _check((initial, frames)) == (
        (0, 3, 5, 9, 1, 7, 2, 6),
        (3, 9, 1, 7, 2, 6, 0, 4),
        (3, 9, 1, 7, 2, 6, 0, 4),
        (3, 9, 1, 7, 8, 2, 6, 0),
        (0, 1, 3, 5, 7, 8, 9, 2),
        (0, 3, 5, 9, 1, 7, 8, 2),
        (0, 3, 5, 9, 1, 7, 8, 2),
        (116, 119, 121, 125, 117, 123, 124, 118))


def _boundaries():
    # The challenger moves from before to after the old eighth position.
    initial = (("A_open", 50), ("A_roof", 0), ("B_open", 100), ("C_open", 100))
    frames = []
    for pair in ((8, 0), (0, 8)):
        items = (4,) * 7 + pair + (2,) * 55
        for wet in (37, 38, 62, 63, 62, 38, 37, 0):
            frames.append(((("C_open", wet),), items))
    _check((initial, tuple(frames)))


def _simultaneous():
    # All 25 by 25 transitions between two badges among fixed competitors.
    def patch(x, y):
        return (("A_open", x), ("B_open", y))

    fixed = (("C_open", 100), ("D_open", 75), ("E_open", 50), ("F_open", 0))
    items = (0, 8, 12, 4, 4, 0, 16, 8, 12, 0, 8, 16, 4) + (20,) * 35
    states = tuple(patch(x, y) for x, y in product(range(0, 101, 25), repeat=2))
    for old in states:
        for group in (states[:12], states[12:]):
            frames = [((), items)]
            for new in group:
                frames.extend(((new, items), (old, items)))
            _check((fixed + old, tuple(frames)))


def _other_layouts(seed):
    rng = Random(seed)
    keys = tuple(bay + channel for bay in "PONMLKJIHGFEDCBA"
                 for channel in ("_awning", "_roof", "_open"))
    initial = tuple((name, 0 if name.endswith("_awning") else 50) for name in keys)
    frames = []
    for size in (8, 2048, 9, 127, 192, 512):
        items = tuple(rng.randrange(64) for _ in range(size))
        for count in (0, 1, 3, len(keys)):
            changes = tuple((s, rng.randrange(2) if s.endswith("_awning") else rng.randrange(101))
                            for s in rng.sample(keys, count))
            frames.append((changes, items))
    _check((initial, tuple(frames)))


def main():
    if not __debug__:
        raise SystemExit("Please run with assertions enabled")
    name = w.label()
    assert type(name) is str and fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    assert w.k() == 8
    for x in range(201):
        assert _integer(w.post(x)) and w.post(x) == sum(x >= t for t in (25, 75, 125, 175))
    assert w.score(3, {"A_awning": 1, "A_roof": 7}.__getitem__) == 14
    assert w.score(3, {"A_awning": 0, "A_open": 90}.__getitem__) == 180
    _hand_example()
    _boundaries()
    _simultaneous()
    kept = {}
    for seed in (1, 2):
        data = w.cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == w.cases(seed)
        for kind, payload in data.items():
            answers = _check(payload, ordinary=(kind == "ordinary"))
            kept[seed, kind] = (payload, answers, repr(answers))
            changes = sum(x != y for x, y in zip(answers, answers[1:]))
            total = sum(len(items) for _, items in payload[1])
            print(f"Seed {seed} {kind} covers {total} positions and {changes} list changes")
        _other_layouts(seed)
    for kind in ("ordinary", "adverse"):
        assert kept[1, kind][0] != kept[2, kind][0]
    for payload, answers, snapshot in kept.values():
        assert w.special(payload) == answers and repr(answers) == snapshot
    assert w.label() == name
    print("All ordered replies passed")


if __name__ == "__main__":
    main()
