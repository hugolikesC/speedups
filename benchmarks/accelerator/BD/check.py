"""Check all rain tiles against fresh evaluations and known examples."""

import re

from workload import cases, label, post, score, special


def integer(x):
    assert type(x) is int and abs(x) < 2**63


def bounded(data):
    text = repr(data)
    assert text.isascii() and len(text) <= 1048576


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and 1 <= len(initial) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    names = {f"{tag}{i}" for tag in ("chance", "local", "regional") for i in range(32)}

    def pairs(rows):
        assert type(rows) is tuple
        seen = set()
        for pair in rows:
            assert type(pair) is tuple and len(pair) == 2
            key, v = pair
            assert type(key) is str and re.fullmatch("[A-Za-z0-9_]{1,32}", key)
            assert key in names and key not in seen
            seen.add(key)
            integer(v)
            if key.startswith("chance"):
                assert 0 <= v <= 100
            else:
                assert (-1 if key.startswith("local") else 0) <= v <= 1000
        return seen

    assert pairs(initial) == names
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        pairs(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        for item in items:
            integer(item)
            assert 0 <= item < 256 and item // 8 + item % 8 < 32
        total += len(items)
    assert 1024 <= total <= 24000
    bounded(payload)


def direct(payload):
    initial, frames = payload
    weather = dict(initial)
    out = []
    for changes, items in frames:
        weather.update(changes)
        line = []
        for item in items:
            raw = score(item, weather.__getitem__)
            integer(raw)
            shown = post(raw)
            integer(shown)
            line.append(shown)
        out.append(tuple(line))
    return tuple(out)


def exact(result, expected):
    assert type(result) is tuple and len(result) == len(expected)
    for t, (got, wanted) in enumerate(zip(result, expected)):
        assert type(got) is tuple
        for value in got:
            integer(value)
        assert got == wanted, (t, got, wanted)
    bounded(result)


def verify(payload):
    validate(payload)
    expected = direct(payload)
    actual = special(payload)
    exact(actual, expected)
    # Repeat with a one-pass frame source and different initial field order.
    initial, frames = payload
    exact(special((initial[::-1], iter(frames))), expected)
    return actual, expected


def hand_check():
    fields = {f"{tag}{i}": 0 for tag in ("chance", "local", "regional") for i in range(32)}
    fields.update(chance0=50, local0=4, regional0=40, local1=-1, regional1=10,
                  chance2=75, local2=-1, regional2=20)
    edits = ((), (("regional0", 60), ("regional1", 15)), (("chance1", 100),),
             (("local0", -1),), (("chance0", 0), ("local1", 0)),
             (("chance0", 75), ("local0", 4), ("local1", 4), ("chance2", 0)),
             (("chance0", 50), ("local0", 6), ("regional2", 40)), (("chance2", 25),))
    # A, A+B, A+B+C, B, B+C, C and two repeats. The same tiles serve 16 screens.
    items = (0, 1, 2, 8, 9, 16, 0, 2) * 16
    example = (tuple(fields.items()), tuple((change, items) for change in edits))
    manual = ((0, 0, 2, 0, 2, 2, 0, 2), (0, 0, 2, 0, 2, 2, 0, 2),
              (0, 2, 3, 2, 3, 2, 0, 3), (3, 5, 6, 2, 3, 2, 3, 6),
              (0, 0, 2, 0, 2, 2, 0, 2), (0, 1, 1, 0, 0, 0, 0, 1),
              (0, 1, 1, 0, 0, 0, 0, 1), (0, 1, 2, 0, 1, 1, 0, 2))
    answer, _ = verify(example)
    exact(answer, tuple(line * 16 for line in manual))
    reads = []

    def read(key):
        reads.append(key)
        return fields[key]

    assert score(2, read) == 1700
    assert reads == ["chance0", "local0", "chance1", "chance2", "local2", "regional2"]
    assert tuple(map(post, (0, 499, 500, 1499, 1500))) == (0, 0, 1, 1, 2)


def all_windows():
    initial = tuple((f"{tag}{i}", default) for i in range(32)
                    for tag, default in (("chance", 100), ("local", -1), ("regional", 1000)))
    items = tuple(8 * start + length - 1 for length in range(1, 9)
                  for start in range(33 - length))
    assert len(items) == 228
    updates = ((), (("regional31", 0),), (("local7", 4),), (("chance8", 0),),
               (("regional7", 22), ("chance31", 0)), (("local7", -1),),
               (("local0", 9), ("chance30", 3)), (("regional31", 0),))
    verify((initial, tuple((update, items if i % 2 else items[::-1])
                           for i, update in enumerate(updates))))


def describe(seed, name, payload, answer):
    initial, frames = payload
    state = dict(initial)
    last = {}
    switches = direct_slots = shared_slots = 0
    for frame, (changes, items) in enumerate(frames):
        direct_slots += sum(1 + item % 8 for item in items)
        if frame == 0 or changes:
            shared_slots += 32
        state.update(changes)
        for i in range(32):
            source = ("dry" if not state[f"chance{i}"] else
                      "regional" if state[f"local{i}"] < 0 else "local")
            switches += i in last and last[i] != source
            last[i] = source
    assert switches > 0
    print(seed, name, len(frames), "frames,", sum(len(items) for _, items in frames),
          "items,", sum(len(changes) for changes, _ in frames), "updates,",
          switches, "source changes,", len({y for line in answer for y in line}),
          "distinct displayed amounts")
    print("  Slot evaluations for fresh and shared calculations", direct_slots, shared_slots)


def main():
    title = label()
    assert type(title) is str and re.fullmatch("[A-Za-z0-9 -]{1,60}", title)
    hand_check()
    all_windows()
    prior = {}
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed) and label() == title
        assert jobs["ordinary"] != jobs["adverse"]
        for name, payload in jobs.items():
            if name in prior:
                assert prior[name][0] != payload[0] and prior[name][1] != payload[1]
            got, expected = verify(payload)
            saved.append((got, expected))
            describe(seed, name, payload, got)
        prior = jobs
    for actual, expected in saved:
        exact(actual, expected)
    print("Hand example, all windows, ordered values, types and retained replies passed.")


if __name__ == "__main__":
    main()
