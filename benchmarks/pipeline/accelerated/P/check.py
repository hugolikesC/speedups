"""Independent ranking rules, exact wire comparisons and writer stress checks."""
import json

if __package__:
    from .stream import cases
else:
    from stream import cases


def _wire(names, values):
    return (json.dumps(sorted(zip(names, values)), ensure_ascii=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("ascii")


def _copy(values):
    return tuple((" " + v)[1:] if type(v) is str else v for v in values)


def _compare(names, frames, factory):
    # Interleave independent writers in opposite orders, then restart.
    forward = factory(names)
    backward = factory(_copy(names))
    expected = [_wire(names, frame) for frame in frames]
    held = []
    for i, frame in enumerate(frames):
        saved = _copy(frame)
        answer = forward.encode(frame)
        assert type(answer) is bytes and answer == expected[i]
        assert saved == frame
        reverse = backward.encode(_copy(frames[-1 - i]))
        assert type(reverse) is bytes and reverse == expected[-1 - i]
        held.append(answer)
    again = factory(names)
    for frame, wire in zip(frames, expected):
        assert again.encode(_copy(frame)) == wire
    assert held == expected
    return sum(map(len, expected))


def _validate(sample, ranked):
    assert type(sample) is tuple and len(sample) == 3
    names, frames, factory = sample
    assert type(names) is tuple and 4 <= len(names) <= 800
    assert len(set(names)) == len(names) and callable(factory)
    assert all(type(s) is str and len(s) <= 2048 for s in names)
    assert type(frames) is list and 40 <= len(frames) <= 200
    assert 1_000 <= len(names) * len(frames) <= 30_000
    size = len(names) // 3
    assert names == tuple(f"{field}/{i:03d}" for field in ("name", "place", "score")
                          for i in range(1, size + 1))

    changed = []
    previous = before = None
    tied = absent = held = False
    for frame in frames:
        assert type(frame) is tuple and len(frame) == len(names)
        players, places, scores = frame[:size], frame[size:2 * size], frame[2 * size:]
        assert all(type(name) is str and len(name) <= 2048 for name in players)
        assert all(p is None or (type(p) is int and 1 <= p <= size) for p in places)
        assert all(type(score) is int and 0 <= score <= 100 for score in scores)
        # The numeric suffix identifies a seat even after a display-name edit.
        seats = [int(name[-3:]) for name in players]
        assert sorted(seats) == list(range(1, size + 1))
        active = [s for p, s in zip(places, scores) if p is not None]
        tied |= len(set(active)) < len(active)
        absent |= len(active) < size
        for p, score in zip(places, scores):
            if p is None:
                held |= score > 0
            else:
                assert p == 1 + sum(other > score for other in active)
        if ranked:
            keys = [(p if p is not None else size + 1, seat) for p, seat in zip(places, seats)]
            assert keys == sorted(keys)
        else:
            assert seats == sorted(seats)
        by_seat = dict(zip(seats, scores))
        if previous is not None:
            changed.append(sum(a != b for a, b in zip(frame, previous)))
            deltas = [by_seat[i] - before[i] for i in seats]
            if ranked:
                assert all(delta in (0, 1) for delta in deltas)
            else:
                assert sum(map(abs, deltas)) <= 1
        previous, before = frame, by_seat
    assert tied and absent
    if ranked:
        assert sum(changed) > len(changed) * len(names) // 2
    else:
        assert held and 0 in changed and sum(changed) < len(changed) * len(names) // 10
    total = _compare(names, frames, factory)
    assert total < 4 * 1024**2
    return total, sum(changed), len(names) * len(changed), changed.count(0)


def _edges(factory):
    labels = ("é", "Z", "a", "a\n", "", "a\u0000", "%s", "{}", "a\t", '"', "\\", "e\u0301",
              "\ud800", "\udfff", "\U0001f600", "\ud83d\ude00", "界" * 2048)
    atoms = (None, 1, "1", 0, "null", -10**18, 10**18, "\U0001f600", "\ud83d\ude00", "", "é",
             "e\u0301", "\x00\t\n\r\\\"", "\ud800", "\udfff", "%s{0}", "界" * 2048)
    for width in (4, 15, 16, 17, 33):
        names = (labels + tuple(f"id/{i:02d}" for i in range(width)))[:width]
        base = (atoms * 2)[:width]
        frames = [base, _copy(base), tuple(reversed(base)), base]
        for position in (0, width - 1, min(15, width - 1), min(16, width - 1)):
            for value in (None, 0, "0", -10**18, 10**18, '"%\\'):
                edited = list(base)
                edited[position] = value
                frames.append(tuple(edited))
        frames.append(base)
        _compare(names, frames, factory)

    # Cycle through more distinct scalar values than the token table holds.
    names = tuple(f"row/{i:02d}" for i in reversed(range(17)))
    updates = [tuple(f"new {step}/{i}" for i in range(14)) + (None, step, -step)
               for step in range(60)]
    _compare(names, updates + [updates[0], updates[-1]], factory)

    # Exercise the largest allowed permutation and bulk dictionary lookup.
    names = tuple(f"field/{i:03d}" for i in reversed(range(800)))
    wide = tuple((None, i, -i, "é")[i % 4] for i in range(800))
    _compare(names, [wide, tuple(reversed(wide)), wide, _copy(wide)], factory)


def check():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and data.keys() == {"quiz-ranked-board", "quiz-seat-updates"}
        assert data == cases(seed)
        for name, sample in data.items():
            total, changed, slots, repeats = _validate(sample, name == "quiz-ranked-board")
            print(f"seed {seed}  {name}  {total} bytes  {changed}/{slots} changed  {repeats} repeats")
            if seed == 1:
                _edges(sample[2])


if __name__ == "__main__":
    check()
