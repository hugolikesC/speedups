"""Check exact responses against direct evaluation on the current frame."""

from workload import cases, label, post, score, special


SLOTS = tuple(f"open_{i}" for i in range(21))
LAYOUTS = ("rows", "tables", "circle")
CAPACITIES = tuple(f"{mode}_{i}" for mode in LAYOUTS for i in range(1, 9))


def integer(x):
    return type(x) is int and abs(x) < 2**63


def fields(pairs):
    assert type(pairs) is tuple and len(pairs) <= 128
    seen = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        key, value = pair
        assert type(key) is str and key.isascii() and 1 <= len(key) <= 32
        assert all(c.isalnum() or c == "_" for c in key)
        assert key not in seen and integer(value)
        assert key in SLOTS or key in CAPACITIES
        assert 0 <= value <= (255 if key in SLOTS else 256)
        seen.add(key)
    return seen


def direct(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert fields(initial) == set(SLOTS + CAPACITIES)
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    assert len(repr(payload).encode("ascii")) <= 2**20
    values = dict(initial)
    answers = []
    count = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert fields(changes) <= values.keys()
        values.update(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        count += len(items)
        out = []
        for item in items:
            assert integer(item) and 0 <= item < 3 * 21 * 256
            raw = score(item, values.__getitem__)
            assert integer(raw) and (raw == 0 or 256 <= raw < 9 * 256)
            code = post(raw)
            assert integer(code)
            out.append(code)
        answers.append(tuple(out))
    assert 1024 <= count <= 24000
    return tuple(answers)


def compare(payload):
    expected = direct(payload)
    result = special(payload)
    assert type(result) is tuple and len(result) == len(expected)
    assert len(repr(result).encode("ascii")) <= 2**20
    for i, (page, want) in enumerate(zip(result, expected)):
        assert type(page) is tuple and all(integer(x) for x in page)
        assert page == want, (i, page, want)
    return result, expected


def configuration():
    values = (23,) + (0,) * 20
    values += (18, 12, 20, 0, 30, 36, 55, 256)
    values += (0, 8, 6, 12, 72, 21, 13, 0)
    values += (1, 6, 7, 12, 13, 18, 19, 255)
    return tuple(reversed(tuple(zip(SLOTS + CAPACITIES, values))))


def hand_check():
    initial = configuration()
    # Slot zero, rows layout, party sizes 6, 7, 12, 13, 18, 19, 30 and 31.
    items = (5, 6, 11, 12, 17, 18, 29, 30) * 16
    substitutions = ((), (("rows_5", 24), ("open_0", 18)), (("open_0", 128),),
                     (("open_0", 0),), (("open_0", 0), ("rows_8", 0)),
                     (("open_0", 128),), (("rows_8", 256),),
                     (("rows_5", 30), ("open_0", 23)))
    result, _ = compare((initial, tuple((edit, items) for edit in substitutions)))
    first = (12, 11, 11, 10, 10, 30, 50, 0) * 16
    second = (21, 20, 20, 51, 51, 50, 0, 0) * 16
    large = (82,) * 128
    none = (0,) * 128
    assert result == (first, second, large, none, none, none, large, first)

    values = dict(initial)
    reads = []

    def observe(field):
        reads.append(field)
        return values[field]

    assert score(18, observe) == 3 * 256 + 1
    assert reads == ["open_0", "rows_1", "rows_2", "rows_3"]
    reads.clear()
    values["open_0"] = 0
    assert score(18, observe) == 0 and reads == ["open_0"]


def sweeps():
    initial = configuration()
    sizes = (1, 2, 5, 6, 7, 11, 12, 13, 17, 18, 19, 20, 21, 72, 255, 256)
    items = tuple(page * 256 + n - 1 for page in range(63) for n in sizes)
    frames = []
    for first in range(0, 256, 21):
        changes = tuple((name, (first + i) % 256) for i, name in enumerate(SLOTS))
        frames.append((changes, items))
    compare((initial, tuple(frames)))

    frames = []
    for i, mask in enumerate((255, 254, 128, 16, 129, 1, 85, 0)):
        slot = 3 * i % 21
        changes = ((SLOTS[slot], mask),) + tuple(
            (name, (i * 41 + j * 37) % 257) for j, name in enumerate(CAPACITIES))
        items = tuple((mode * 21 + slot) * 256 + offset
                      for mode in range(3) for offset in range(256))
        frames.append((changes, items))
    compare((initial, tuple(frames)))


def main():
    title = label()
    assert type(title) is str and title.isascii() and 1 <= len(title) <= 60
    assert all(c.isalnum() or c in " -" for c in title)
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, payload in jobs.items():
            if previous is not None:
                assert payload != previous[name]
            result, expected = compare(payload)
            saved.append((result, expected))
            initial, frames = payload
            assert special((initial, frames[:8])) == expected[:8]
            requests = [item for _, items in frames for item in items]
            print(seed, name, len(frames), "frames,", len(requests), "requests,",
                  len(set(requests)), "different requests,",
                  sum(len(changes) for changes, _ in frames), "replacements")
        assert jobs == cases(seed)
        previous = jobs
    hand_check()
    sweeps()
    for result, expected in saved:
        assert result == expected
    print("All direct and specialist results agree, including retained replies.")


if __name__ == "__main__":
    main()
