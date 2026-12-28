"""Exact checks for short-run printing and five-minute completion quotes."""

import re

import workload


def valid_int(value):
    assert type(value) is int and abs(value) < (1 << 63)


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and 1 <= len(initial) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    assert len(repr(payload).encode("ascii")) <= 1 << 20
    limits = {}
    for i in range(8):
        limits[f"ready{i}"] = (-1, 14400)
        limits[f"tray{i}"] = (0, 3)
        for mode in ("simplex", "duplex"):
            limits[f"{mode}{i}"] = (0, 200)
    for paper in ("plain", "gloss", "recycled", "cover"):
        limits["load_" + paper] = (-1, 1800)

    def check_pairs(pairs):
        assert type(pairs) is tuple
        seen = set()
        for pair in pairs:
            assert type(pair) is tuple and len(pair) == 2
            name, value = pair
            assert type(name) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", name)
            assert name in limits and name not in seen
            seen.add(name)
            valid_int(value)
            low, high = limits[name]
            assert low <= value <= high
        return seen

    assert check_pairs(initial) == set(limits)
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        check_pairs(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        for item in items:
            valid_int(item)
            assert 0 <= item < 16000
        total += len(items)
    assert 1024 <= total <= 24000
    return total


def independent(item, state):
    """Compute seconds by finding each machine's full and partial minutes."""
    bay = item // 4000
    paper = item // 1000 % 4
    name = ("plain", "gloss", "recycled", "cover")[paper]
    mode = "duplex" if item % 1000 >= 500 else "simplex"
    quantity = 1 + item % 500
    durations = []
    for device in (bay * 2, bay * 2 + 1):
        wait = state[f"ready{device}"]
        speed = state[f"{mode}{device}"]
        if wait < 0 or speed == 0:
            continue
        change = 0 if state[f"tray{device}"] == paper else state[f"load_{name}"]
        if change >= 0:
            minutes, leftover = divmod(quantity, speed)
            seconds, residual = divmod(60 * leftover, speed)
            durations.append(wait + change + 60 * minutes + seconds + int(residual != 0))
    seconds = min(durations, default=0)
    return seconds, 1 + (seconds - 1) // 300 if seconds else 0


def direct(payload):
    initial, frames = payload
    state = dict(initial)
    expected = []
    for changes, items in frames:
        state.update(changes)
        answer = []
        for item in items:
            seconds = workload.score(item, state.__getitem__)
            quote = workload.post(seconds)
            valid_int(seconds)
            valid_int(quote)
            assert (seconds, quote) == independent(item, state)
            answer.append(quote)
        expected.append(tuple(answer))
    return tuple(expected)


def verify(payload):
    total = validate(payload)
    wanted = direct(payload)
    answers = workload.special(payload)
    assert type(answers) is tuple and len(answers) == len(wanted)
    assert len(repr(answers).encode("ascii")) <= 1 << 20
    for t, (actual, expected) in enumerate(zip(answers, wanted)):
        assert type(actual) is tuple and len(actual) == len(expected)
        for i, value in enumerate(actual):
            valid_int(value)
            assert value == expected[i], (t, i, value, expected[i])
    return total, answers


def profile_counts(payload):
    """Reconstruct all band profiles without using the invalidation index."""
    initial, frames = payload
    state = dict(initial)
    original = set()
    reduced = set()
    for changes, _ in frames:
        state.update(changes)
        for left, right in workload._BAYS:
            for paper, field in enumerate(workload._LOAD):
                for side in (2, 3):
                    lines = []
                    for press in (left, right):
                        names = press[0], press[1], press[side]
                        lines.append(workload._line(state, names, paper, state[field]))
                    original.add(tuple(sorted(lines)))
    for pair in original:
        key = workload._frontier(*pair)
        assert key == workload._frontier(*reversed(pair))
        reduced.add(key)
        (m, c), (n, d) = pair
        (u, e), (v, f) = key
        for t in range(1, 155):
            full = min(500, max(0, m * t - c, n * t - d))
            kept = min(500, max(0, u * t - e, v * t - f))
            assert kept == full, (pair, key, t)
    return len(original), len(reduced)


def hand_case():
    state = {}
    for i in range(8):
        state[f"ready{i}"] = 120 if i % 2 == 0 else 0
        state[f"tray{i}"] = i % 2
        state[f"simplex{i}"] = 60 if i % 2 == 0 else 30
        state[f"duplex{i}"] = 40 if i % 2 == 0 else 0
    state.update(load_plain=180, load_gloss=120, load_recycled=-1, load_cover=0)
    initial = tuple(reversed(tuple(state.items())))
    # Plain takes min(120 + q, 180 + 2q), gloss min(240 + q, 2q).
    items = (179, 180, 479, 480, 1149, 1150, 1399, 2000, 619, 620)
    expected = (1, 2, 2, 3, 1, 2, 3, 0, 1, 2)
    edits = ((), (("ready0", -1),), (("load_recycled", 0),),
             (("ready1", -1),), (("ready0", 120), ("duplex0", 0)),
             (("tray0", 2), ("load_recycled", -1)), (("tray0", 2),), ())
    frames = tuple((edit, items * 13) for edit in edits)
    _, actual = verify((initial, frames))
    assert actual[0] == expected * 13 and actual[3] == (0,) * 130
    assert actual[5] == actual[6] == actual[7]

    # A paused second press and a loaded first one should require no setup
    # fields. With a different tray the same ticket needs the load delay.
    state["ready1"] = -1
    seen = []

    def read(field):
        seen.append(field)
        return state[field]

    assert workload.score(179, read) == 300
    assert seen == ["ready0", "simplex0", "tray0", "ready1"]
    state["tray0"] = 1
    seen.clear()
    assert workload.score(179, read) == 480
    assert seen == ["ready0", "simplex0", "tray0", "load_plain", "ready1"]
    return initial


def edge_cases():
    initial = hand_case()
    # Ask for every quantity in every band with arbitrary order and repeats.
    blocks = tuple(((), tuple(range(start + 1999, start - 1, -1)))
                   for start in range(0, 16000, 2000))
    verify((initial, blocks))

    items = tuple(range(500)) + (499, 0, 0, 500, 999, 1000, 1999, 15999)
    changes = (
        (("ready0", 14400), ("ready1", -1), ("tray0", 3), ("load_plain", 1800),
         ("simplex0", 1)),
        (("ready1", 0), ("simplex1", 200), ("tray1", 0)),
        (("ready0", 0), ("simplex0", 200), ("load_plain", 0), ("ready1", 1)),
        (("simplex0", 0), ("simplex1", 0)),
        (("simplex0", 7), ("simplex1", 17), ("ready1", 750)),
        (("simplex0", 39), ("simplex1", 40), ("ready1", 17)),
        (("load_plain", -1), ("tray1", 2)),
        (("tray1", 0), ("ready1", 299), ("simplex1", 60)),
        (("ready1", 300),),
        (("ready1", 301),),
    )
    _, output = verify((initial, tuple((update, items) for update in changes)))
    assert output[0][499] == 154 and output[1][0] == 1
    assert output[3][:500] == output[6][:500] == (0,) * 500
    assert output[7][0] == 1 and output[8][0] == output[9][0] == 2


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    edge_cases()
    kept = {}
    for seed in (1, 2):
        data = workload.cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert all(type(name) is str for name in data)
        assert data == workload.cases(seed) and label == workload.label()
        assert data["ordinary"] != data["adverse"]
        for name, payload in data.items():
            total, results = verify(payload)
            initial, frames = payload
            assert 3000 <= total <= 8000
            # A shorter job must reproduce exactly the prefix of saved replies.
            head = (initial, frames[:12])
            assert verify(head)[1] == results[:12]
            distinct = len({item for _, items in frames for item in items})
            edits = sum(len(changes) for changes, _ in frames)
            empty = sum(not changes for changes, _ in frames)
            missing = sum(row.count(0) for row in results)
            pairs, strips = profile_counts(payload)
            print(f"seed={seed} {name} frames={len(frames)} items={total} "
                  f"distinct={distinct} edits={edits} quiet={empty} no_quote={missing} "
                  f"pairs={pairs} reduced={strips}")
            kept[seed, name] = payload, results
        assert data == workload.cases(seed)
    for name in ("ordinary", "adverse"):
        left = kept[1, name]
        right = kept[2, name]
        assert left[0] != right[0] and left[1] != right[1]
    for payload, saved in kept.values():
        assert saved == direct(payload)
    print(label, "PASS")


if __name__ == "__main__":
    main()
