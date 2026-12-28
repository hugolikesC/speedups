"""Direct frame comparisons and independent checks of pottery stock bands."""

import re

import workload


GLAZES = ("ash", "ink", "sand", "jade", "mist", "honey", "cloud", "slate")
FORMS = ("cup", "saucer", "mug", "plate", "side", "bowl", "beaker")
MAXIMUM = (1 << 63) - 1


def integer(value):
    return type(value) is int and -MAXIMUM <= value <= MAXIMUM


def fields():
    return tuple(g + "_" + f + suffix for g in GLAZES for f in FORMS
                 for suffix in ("", "_held"))


def check_pairs(pairs):
    assert type(pairs) is tuple
    names = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", name)
        assert name not in names and integer(value)
        names.add(name)
    return names


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    names = check_pairs(initial)
    assert names == set(fields()) and 1 <= len(initial) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert check_pairs(changes) <= names
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert all(integer(i) and 0 <= i < 512 for i in items)
        total += len(items)
    assert 1024 <= total <= 24000
    assert len(repr(payload).encode("ascii")) <= 1 << 20


def direct(payload):
    initial, frames = payload
    stock = dict(initial)
    answers = []
    for changes, items in frames:
        stock.update(changes)
        row = []
        for item in items:
            count = workload.score(item, stock.__getitem__)
            badge = workload.post(count)
            assert integer(count) and count >= 0 and integer(badge)
            assert badge == sum(count >= cut for cut in (1, 2, 4))
            row.append(badge)
        answers.append(tuple(row))
    return tuple(answers)


def verify(payload):
    validate(payload)
    expected = direct(payload)
    result = workload.special(payload)
    assert type(result) is tuple and len(result) == len(expected)
    for row, want in zip(result, expected):
        assert type(row) is tuple and all(integer(v) for v in row)
        assert row == want
    assert len(repr(result).encode("ascii")) <= 1 << 20
    return result


def describe(seed, name, payload):
    result = verify(payload)
    initial, frames = payload
    prefix = initial, frames[:len(frames) // 2]
    assert verify(prefix) == result[:len(prefix[1])]
    assert len(set(result)) > 1
    state = dict(initial)
    raw_changes = band_changes = requested = repeats = 0
    for frame, (edits, items) in enumerate(frames):
        before = state.copy()
        state.update(edits)
        requested += len(items)
        repeats += len(items) - len(set(items))
        if not frame:
            continue
        touched, visible = set(), set()
        for key, _ in edits:
            if before[key] == state[key]:
                continue
            glaze = key.split("_")[0]
            touched.add(glaze)
            form = key.removesuffix("_held")
            old = max(0, before[form] - max(0, before[form + "_held"]))
            new = max(0, state[form] - max(0, state[form + "_held"]))
            if any(min(old, new) < t <= max(old, new) for t in (1, 2, 4, 6, 8, 12, 16, 24)):
                visible.add(glaze)
        raw_changes += len(touched)
        band_changes += len(visible)
    assert 0 < band_changes <= raw_changes and repeats > 0
    print(seed, name, len(frames), requested, repeats, raw_changes, band_changes)
    return result


def hand_example():
    initial = tuple((key, 0) for key in fields())
    items = (28, 29, 30, 31, 1, 8, 29, 6)
    # The first four requests ask for matching cups and saucers.
    updates = (
        (("ash_cup", 9), ("ash_cup_held", 1), ("ash_saucer", 6), ("ash_saucer_held", 1)),
        (("ash_cup", 4), ("ash_cup_held", 2)),
        (("ash_cup_held", 1), ("ash_cup", 3)),
        (("ash_cup_held", 0),),
        (("ash_cup", 1), ("ash_cup_held", 1)),
        (("ash_cup", 0), ("ash_cup_held", 0)),
        (("ash_cup", 1),),
        (),
    )
    frames = tuple((changes, items * 16) for changes in updates)
    a = (3, 2, 1, 0, 3, 0, 2, 1)
    b = (2, 1, 0, 0, 1, 0, 1, 1)
    c = (0, 0, 0, 0, 0, 0, 0, 1)
    d = (1, 0, 0, 0, 0, 0, 0, 1)
    assert verify((initial, frames)) == tuple(row * 16 for row in (a, b, b, b, c, c, d, d))
    reads = []

    def insufficient(field):
        reads.append(field)
        return 5

    assert workload.score(63, insufficient) == 0 and reads == ["ash_plate"]


def boundaries():
    names = fields()
    initial = tuple((key, 0) for key in reversed(names))
    items = tuple(range(512))
    frames = []
    for offset in range(28):
        edits = []
        for i, key in enumerate(names[::2]):
            hold = (i + offset) % 5
            count = (3 * i + offset) % 28
            edits.extend(((key + "_held", hold), (key, count + hold)))
        frames.append((tuple(edits), items if offset % 2 else items[::-1]))
    for ready, held in ((MAXIMUM, -MAXIMUM), (MAXIMUM, MAXIMUM),
                        (-MAXIMUM, MAXIMUM), (MAXIMUM, MAXIMUM - 1)):
        edits = tuple((key, held if key.endswith("_held") else ready) for key in names)
        frames.append((edits, items))
    frames.append(((), items * 4))
    result = verify((initial, tuple(frames)))
    assert result[-5] == (3,) * 512
    assert result[-4] == result[-3] == (0,) * 512
    assert result[-2] == (1, 0, 0, 0) * 128
    assert result[-1] == result[-2] * 4


def changing_reads():
    # The pack stays unavailable while its dependency list grows twice.
    stock = dict.fromkeys(fields(), 0)
    stock.update(ash_cup_held=2, ash_saucer=3, ash_saucer_held=3)
    initial = tuple(stock.items())
    edits = ((), (("ash_cup", 2),), (("ash_cup_held", 0),),
             (("ash_saucer_held", 0),), (("ash_cup", 0),),
             (("ash_saucer", 1),), (("ash_cup", 8),), ())
    result = verify((initial, tuple((edit, (28,) * 128) for edit in edits)))
    assert tuple(row[0] for row in result) == (0, 0, 0, 2, 0, 0, 1, 1)
    seen = []

    def read(field):
        seen.append(field)
        return stock[field]

    for edit, expected in zip(edits, (1, 2, 4, 4, 1, 1, 4, 4)):
        stock.update(edit)
        seen.clear()
        workload.score(28, read)
        assert len(seen) == expected


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    print("seed stream frames items within_frame_repeats raw_glaze_changes changed_glaze_bands")
    saved = {}
    for seed in (1, 2):
        streams = workload.cases(seed)
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert streams == workload.cases(seed)
        for name, payload in streams.items():
            result = describe(seed, name, payload)
            if seed == 1:
                saved[name] = payload, result
            else:
                old, answers = saved[name]
                assert old[0] != payload[0] and old[1] != payload[1]
                assert result != answers
        assert streams == workload.cases(seed)
    hand_example()
    boundaries()
    changing_reads()
    for payload, result in saved.values():
        assert result == direct(payload) == workload.special(payload)
    print("all checks passed")


if __name__ == "__main__":
    main()
