"""Differential checks for programme-start badges, including every request mask."""

from bisect import bisect_right
from string import ascii_letters, digits

from workload import cases, label, post, score, special


def integer(x):
    return type(x) is int and abs(x) < 2**63


def ascii_limit(data):
    text = repr(data)
    assert text.isascii() and len(text) <= 1024 * 1024
    return text


def fields(pairs, valid):
    assert type(pairs) is tuple
    seen = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and 1 <= len(name) <= 32
        assert all(c in ascii_letters + digits + "_" for c in name)
        assert name in valid and name not in seen
        seen.add(name)
        assert integer(value) and -1 <= value <= 14
    return seen


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    universe = {f"q{q}c{c}" for c in range(8) for q in range(16)}
    assert 1 <= len(initial) <= 128 and fields(initial, universe) == universe
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        fields(changes, universe)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert all(integer(i) and 0 <= i < 13 * 256 and (i & 255) for i in items)
        total += len(items)
    assert 1024 <= total <= 24000
    ascii_limit(payload)


def exact(answers, expected):
    assert type(answers) is tuple and len(answers) == len(expected)
    for frame, wanted in zip(answers, expected):
        assert type(frame) is tuple and all(integer(x) for x in frame)
        assert frame == wanted, (frame, wanted)
    ascii_limit(answers)


def reference(item, data):
    # Enumerate absolute programme times, independently of the scan order.
    q, group = divmod(item, 256)
    starts = [15 * t + data[t][c] for c in range(8) if group & (1 << c)
              for t in range(q, q + 4) if data[t][c] >= 0]
    return min(starts, default=15 * q + 60) - 15 * q


def verify(name, payload):
    before = ascii_limit(payload)
    initial, frames = payload
    current = dict(initial)
    direct = []
    reads = changes_seen = 0

    def read(key):
        nonlocal reads
        assert type(key) is str
        reads += 1
        return current[key]

    for changes, items in frames:
        current.update(changes)
        changes_seen += len(changes)
        data = [[current[f"q{q}c{c}"] for c in range(8)] for q in range(16)]
        row = []
        for item in items:
            wait = score(item, read)
            wanted = reference(item, data)
            assert integer(wait) and wait == wanted, (item, wait, wanted)
            badge = post(wait)
            assert integer(badge) and badge == bisect_right((1, 5, 15, 30, 60), wanted)
            row.append(badge)
        direct.append(tuple(row))
    expected = tuple(direct)
    result = special(payload)
    exact(result, expected)
    assert repr(payload) == before
    print(name, "frames", len(frames), "requests", sum(map(len, expected)),
          "replacements", changes_seen, "direct field reads", reads)
    return result, expected


def every_request():
    order = tuple((q, c) for c in range(7, -1, -1) for q in range(15, -1, -1))
    initial = tuple((f"q{q}c{c}", 0) for q, c in order)
    requests = tuple(256 * q + m for m in range(255, 0, -1) for q in range(13))
    frames = []
    for mode in range(4):
        edits = []
        for q, c in order:
            if mode == 0:
                minute = -1
            elif mode == 1:
                minute = (3 * c + q) % 16 - 1
            elif mode == 2:
                minute = (0, 1, 4, 5, 14, 7, 9, 13)[c] if q % 4 == 3 else -1
            else:
                minute = 0
            edits.append((f"q{q}c{c}", minute))
        frames.append((tuple(edits), requests[:1660]))
        frames.append(((), requests[1660:]))
    return initial, tuple(frames)


def hand_example():
    data = {f"q{q}c{c}": -1 for q in range(16) for c in range(8)}
    data.update(q0c0=7, q0c1=3, q1c0=0, q2c2=10, q3c3=14, q15c7=14)
    requests = (1, 2, 3, 4, 8, 16, 257, 3200, 3)
    changes = (("q0c1", -1), ("q1c1", 14), ("q2c2", -1), ("q0c3", 8), ("q0c0", 0))
    small = tuple(data.items()), (((), requests), (changes, requests))
    result, expected = verify("hand", small)
    exact(result, ((2, 1, 1, 4, 4, 5, 0, 4, 1), (0, 3, 0, 5, 2, 5, 0, 4, 0)))
    return result, expected


def main():
    text = label()
    assert type(text) is str and 1 <= len(text) <= 60 and text.isascii()
    assert all(c in ascii_letters + digits + " -" for c in text)
    assert text == label()
    saved = [hand_example()]
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, payload in jobs.items():
            validate(payload)
            if name in previous:
                old_initial, old_frames = previous[name]
                assert old_initial != payload[0] and old_frames != payload[1]
            previous[name] = payload
            saved.append(verify(f"{seed} {name}", payload))
    edge = every_request()
    validate(edge)
    saved.append(verify("all request codes", edge))
    for result, expected in saved:
        exact(result, expected)
    print("PASS")


if __name__ == "__main__":
    main()
