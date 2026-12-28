"""Fresh-frame, type, boundary and dependency checks for the paper planner."""

import re

import workload


def integer(value):
    assert type(value) is int and abs(value) < 2**63


def check_fields(pairs, fields, initial=False):
    assert type(pairs) is tuple
    seen = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        key, value = pair
        assert type(key) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", key)
        assert key not in seen and (initial or key in fields)
        integer(value)
        if key.startswith("run_"):
            assert re.fullmatch(r"run_[1-9][0-9]{0,3}", key)
            assert 0 <= value <= 1000000
        elif key == "offset_at":
            assert 1 <= value <= 1000000
        elif key.endswith("_pages"):
            assert 1 <= value <= 256
        elif key.endswith("_bp"):
            assert 0 <= value <= 10000
        else:
            assert key.endswith("_setup") and 0 <= value <= 100000
        seen.add(key)
    fields.update(pairs)


def independent(code, fields):
    """Use ceiling division on the total including the percentage allowance."""
    group, pages = divmod(code, 10000)
    quantity = fields[f"run_{group}"]
    if not quantity:
        return 0, 0
    prefix = "digital_" if quantity < fields["offset_at"] else "offset_"
    forms = -(-pages // fields[prefix + "pages"])
    inflated = quantity * (10000 + fields[prefix + "bp"])
    raw = forms * (fields[prefix + "setup"] - (-inflated // 10000))
    return raw, -(-raw // 500)


def direct(payload):
    assert type(payload) is tuple and len(payload) == 2
    assert len(repr(payload).encode("ascii")) <= 2**20
    initial, frames = payload
    assert 1 <= len(initial) <= 128
    fields = {}
    check_fields(initial, fields, initial=True)
    assert all(f"{p}_{f}" in fields for p in ("digital", "offset")
               for f in ("pages", "bp", "setup"))
    assert "offset_at" in fields
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    replies = []
    total = recurring = raw_changes = pack_changes = 0
    prev = None
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        check_fields(changes, fields)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        raw, packed = [], []
        for item in items:
            integer(item)
            series, pages = divmod(item, 10000)
            assert 1 <= pages <= 9999 and f"run_{series}" in fields
            sheets = workload.score(item, fields.__getitem__)
            packs = workload.post(sheets)
            integer(sheets)
            integer(packs)
            assert (sheets, packs) == independent(item, fields)
            raw.append(sheets)
            packed.append(packs)
        if items == prev:
            recurring += 1
            raw_changes += sum(a != b for a, b in zip(raw, last_raw))
            pack_changes += sum(a != b for a, b in zip(packed, replies[-1]))
        replies.append(tuple(packed))
        prev, last_raw = items, raw
    assert 1024 <= total <= 24000
    return tuple(replies), (total, recurring, raw_changes, pack_changes)


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    assert len(repr(actual).encode("ascii")) <= 2**20
    for answer, target in zip(actual, expected):
        assert type(answer) is tuple and len(answer) == len(target)
        for n in answer:
            integer(n)
        assert answer == target


def hand_case():
    initial = (("run_1", 499), ("run_2", 0), ("offset_at", 501),
               ("digital_pages", 8), ("digital_bp", 0), ("digital_setup", 0),
               ("offset_pages", 16), ("offset_setup", 5), ("offset_bp", 0))
    base = (10008, 10009, 10016, 10017, 20008, 20009, 20016, 20017)
    changes = ((), (("run_1", 500), ("run_2", 250)), (("digital_setup", 1),),
               (("offset_at", 500),), (("offset_setup", 0), ("digital_bp", 1)),
               (("run_1", 0), ("run_2", 499)), (("run_2", 500), ("offset_pages", 8)),
               (("run_1", 1), ("run_2", 0)))
    expected = ((1, 2, 2, 3, 0, 0, 0, 0), (1, 2, 2, 3, 1, 1, 1, 2),
                (2, 3, 3, 4, 1, 2, 2, 2), (2, 2, 2, 3, 1, 2, 2, 2),
                (1, 1, 1, 2, 1, 2, 2, 2), (0, 0, 0, 0, 2, 3, 3, 4),
                (0, 0, 0, 0, 1, 2, 2, 3), (0, 0, 0, 0, 1, 1, 1, 1))
    frames = tuple((edits, (base if i < 7 else base[::-1]) * 16)
                   for i, edits in enumerate(changes))
    return (initial, frames), tuple(x * 16 for x in expected)


def boundaries():
    initial = (("offset_at", 1000), ("digital_pages", 1), ("digital_bp", 0),
               ("digital_setup", 0), ("offset_pages", 256), ("offset_bp", 10000),
               ("offset_setup", 100000), ("run_29", 9), ("run_4", 1000000),
               ("run_9999", 500))
    # Nonconsecutive series, repeated volumes, edits to an absent series and
    # changes in both directions across the same rounding boundary.
    items = (40001, 290001, 40999, 290050, 49999, 290001) * 23
    frames = [((), items)]
    for value in (10, 11, 19, 20, 20, 21, 19, 10, 0, 999, 1000, 1001):
        frames.append(((("run_29", value),), items))
    frames.extend((((("run_9999", 0),), items),
                   ((("offset_pages", 1),), items),
                   ((), (99999999,) * 8), ((), items[::-1])))
    return initial, tuple(frames)


def check_reads(initial):
    fields = dict(initial)
    calls = []

    def read(key):
        calls.append(key)
        return fields[key]

    for copies, press in ((0, None), (500, "digital"), (501, "offset")):
        fields["run_1"] = copies
        calls.clear()
        assert workload.score(10017, read) == independent(10017, fields)[0]
        wanted = ["run_1"]
        if press:
            wanted.append("offset_at")
            wanted.extend(press + suffix for suffix in ("_pages", "_setup", "_bp"))
        assert calls == wanted


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    saved = []
    previous = None
    for seed in (1, 2):
        streams = workload.cases(seed)
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert streams == workload.cases(seed)
        for name, payload in streams.items():
            if previous is not None:
                assert payload != previous[name]
            before = repr(payload)
            expected, stats = direct(payload)
            actual = workload.special(payload)
            exact(actual, expected)
            saved.append((actual, expected))
            initial, frames = payload
            exact(workload.special((initial, frames[:12])), expected[:12])
            assert repr(payload) == before
            print(seed, name, "items", stats[0], "unchanged layouts", stats[1],
                  "sheet and pack changes on those layouts", stats[2:])
        previous = streams

    hand, known = hand_case()
    check_reads(hand[0])
    for name, job in (("hand", hand), ("limits", boundaries())):
        expected, stats = direct(job)
        if name == "hand":
            exact(expected, known)
        actual = workload.special(job)
        exact(actual, expected)
        saved.append((actual, expected))
        print(name, "items", stats[0], "frames", len(expected))
    for actual, expected in saved:
        exact(actual, expected)
    print("PASS")


if __name__ == "__main__":
    main()
