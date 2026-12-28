"""Check every preview against fresh scores and a stable full ranking."""

from workload import cases, k, label, post, score, special


def integer(value):
    assert type(value) is int and abs(value) < (1 << 63)


def validate_pairs(pairs, known=None):
    assert type(pairs) is tuple
    seen = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, minutes = pair
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 32
        assert all(c.isalnum() or c == "_" for c in name)
        assert name not in seen and (known is None or name in known)
        seen.add(name)
        integer(minutes)
        assert 0 <= minutes <= 1440
    return seen


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    assert len(repr(payload).encode("ascii")) <= 1 << 20
    initial, frames = payload
    names = validate_pairs(initial)
    assert 1 <= len(initial) <= 128
    zones = {int(name.split("_")[1]) for name in names}
    assert all(0 <= z < 32 for z in zones)
    assert names == {f"{field}_{z}" for z in zones
                     for field in ("camera", "speaker", "adapter", "open")}
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    integer(k())
    assert k() == 6
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        validate_pairs(changes, names)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert 1 <= k() <= min(256, len(items))
        for item in items:
            integer(item)
            assert item // 8 in zones
        total += len(items)
    assert 1024 <= total <= 24000
    return total


def reference(payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for changes, items in frames:
        state.update(changes)
        levels = []
        for item in items:
            raw = score(item, state.__getitem__)
            integer(raw)
            zone, mask = divmod(item, 8)
            windows = [state[f"open_{zone}"]]
            for bit, part in ((1, "camera"), (2, "speaker"), (4, "adapter")):
                if mask & bit:
                    windows.append(state[f"{part}_{zone}"])
            assert raw == min(windows)
            level = post(raw)
            integer(level)
            assert level == min(6, max(0, raw - 5) // 15)
            levels.append(level)
        order = sorted(range(len(items)), key=levels.__getitem__, reverse=True)
        answers.append(tuple(order[:k()]))
    return tuple(answers)


def check(payload, hand=None):
    total = validate(payload)
    before = repr(payload)
    expected = reference(payload)
    if hand is not None:
        assert expected == hand, expected
    actual = special(payload)
    assert repr(payload) == before
    assert type(actual) is tuple and len(actual) == len(expected)
    assert len(repr(actual).encode("ascii")) <= 1 << 20
    for i, (got, want) in enumerate(zip(actual, expected)):
        assert type(got) is tuple and len(got) == k()
        for pos in got:
            integer(pos)
        assert got == want, (i, got, want)
    return total, actual


def hand_case():
    initial = (("open_0", 110), ("camera_0", 95), ("speaker_0", 35), ("adapter_0", 50),
               ("open_1", 120), ("camera_1", 120), ("speaker_1", 120), ("adapter_1", 120),
               ("open_2", 0), ("camera_2", 60), ("speaker_2", 60), ("adapter_2", 60))
    # The third zone stays closed until a late update beyond all old winners.
    pad = (16,) * 120
    a = (1, 2, 3, 4, 5, 0, 6, 7) + pad
    b = (1, 2, 3, 4, 5, 0, 8, 9, 10, 8) + pad
    c = (0, 8, 8, 2, 1, 9, 9, 7, 7) + pad
    d = (2, 8, 1, 3, 0, 1, 2, 8) + pad
    frames = (((), a),
              ((("speaker_0", 97), ("adapter_0", 96)), a),
              ((("speaker_0", 105),), b),
              ((("open_0", 35),), b),
              ((("camera_0", 0), ("adapter_0", 20)), b),
              ((("open_1", 0),), b),
              ((("open_0", 0),), b),
              ((("camera_0", 100), ("speaker_0", 49)), b),
              ((("open_0", 95), ("open_1", 95)), c),
              ((), d),
              ((("open_2", 120),), d),
              ((), d[:8]))
    first = (0, 1, 2, 3, 4, 5)
    expected = ((0, 5, 3, 4, 1, 2), first, first, (6, 7, 8, 9, 0, 1),
                (6, 7, 8, 9, 1, 5), (1, 5, 3, 0, 2, 4), first, first,
                (0, 1, 2, 4, 5, 6), (1, 2, 4, 5, 7, 0),
                (1, 2, 4, 5, 7, 8), (1, 2, 4, 5, 7, 0))
    check((initial, frames), expected)


def all_profiles():
    fields = tuple(f"{kind}_{i}" for kind in ("adapter", "camera", "open", "speaker")
                   for i in reversed(range(32)))
    limits = (0, 5, 19, 20, 34, 35, 49, 50, 64, 65, 79, 80, 94, 95, 96, 1440)
    for value in range(1441):
        integer(post(value))
        assert post(value) == min(6, max(0, value - 5) // 15)
    initial = tuple((key, 0) for key in fields)
    frames = []
    for step in range(16):
        changes = tuple((key, limits[(step + i // 32 + i) % 16])
                        for i, key in enumerate(fields))
        order = tuple((255 - i + step) % 256 for i in range(256))
        items = order * 8 if step == 0 else order[:8] if step == 1 else order
        frames.append((changes, items))
    check((initial, tuple(frames)))


def main():
    title = label()
    assert type(title) is str and title.isascii() and 1 <= len(title) <= 60
    assert all(c.isalnum() or c in " -" for c in title)
    previous = {}
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        assert jobs["ordinary"] != jobs["adverse"]
        for name, payload in jobs.items():
            assert label() == title and previous.get(name) != payload
            previous[name] = payload
            total, got = check(payload)
            initial, frames = payload
            cut = len(frames) // 2
            _, earlier = check((initial, frames[:cut]))
            assert earlier == got[:cut]
            saved.append((payload, got))
            changed = sum(a != b for a, b in zip(got, got[1:]))
            assert changed > 0
            print(seed, name, len(frames), "frames", total, "positions", changed, "changed replies")
    hand_case()
    all_profiles()
    for job, old in saved:
        assert old == reference(job)
    print("Hand case, all profiles, minute boundaries and retained answers passed")


if __name__ == "__main__":
    main()
