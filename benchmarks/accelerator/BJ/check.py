"""Check the paint search against fresh frame evaluation and a field oracle."""

from workload import cases, label, post, score, special


_LINES = tuple("line%02d" % i for i in range(16))
_FIELDS = _LINES + ("finishes", "stock_only", "budget", "sample")


def check_number(value):
    assert type(value) is int and abs(value) < 2**63


def validate_pairs(pairs):
    assert type(pairs) is tuple
    seen = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and 1 <= len(name) <= 32 and name.isascii()
        assert all(ch.isalnum() or ch == "_" for ch in name)
        assert name in _FIELDS and name not in seen
        seen.add(name)
        check_number(value)
        maximum = {"finishes": 15, "stock_only": 1, "sample": 0xffffff}.get(name, 65535)
        assert 0 <= value <= maximum
    return seen


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert 1 <= len(initial) <= 128 and validate_pairs(initial) == set(_FIELDS)
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    count = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        validate_pairs(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        count += len(items)
        for item in items:
            check_number(item)
            assert 0 <= item < 2**31
    assert 1024 <= count <= 24000
    assert len(repr(payload).encode("ascii")) <= 2**20


def independent(item, settings):
    # Decode into separate fields and check the display rules without caching.
    tag, colour = divmod(item, 256**3)
    line, option = divmod(tag, 8)
    stocked, finish = divmod(option, 4)
    if (settings["line%02d" % line] > settings["budget"]
            or settings["stock_only"] > stocked
            or settings["finishes"] // 2**finish % 2 == 0):
        return -1, 0
    sample = settings["sample"]
    error = 0
    for weight in (2, 4, 3):
        colour, c = divmod(colour, 256)
        sample, s = divmod(sample, 256)
        error += weight * (s - c)**2
    badge = 1 + sum(error <= 9 * limit**2 for limit in (8, 20, 40, 80))
    return error, badge


def direct(payload):
    initial, frames = payload
    settings = dict(initial)
    pages = []
    for changes, items in frames:
        settings.update(changes)
        badges = []
        for item in items:
            value = score(item, settings.__getitem__)
            check_number(value)
            badge = post(value)
            check_number(badge)
            assert (value, badge) == independent(item, settings)
            badges.append(badge)
        pages.append(tuple(badges))
    return tuple(pages)


def verify(reply, expected):
    assert type(reply) is tuple and len(reply) == len(expected)
    for j, (page, correct) in enumerate(zip(reply, expected)):
        assert type(page) is tuple and len(page) == len(correct)
        for value in page:
            check_number(value)
            assert 0 <= value <= 5
        assert page == correct, j
    assert len(repr(reply).encode("ascii")) <= 2**20


def exercise(payload):
    validate(payload)
    before = repr(payload)
    expected = direct(payload)
    saved = special(payload)
    verify(saved, expected)
    initial, frames = payload
    short = (initial, frames[:8])
    validate(short)
    verify(special(short), expected[:8])
    verify(special((initial[::-1], frames)), expected)
    verify(saved, expected)
    assert repr(payload) == before
    return saved


def colour_work(payload, replies):
    """Count distance evaluations implied by the two evaluation rules."""
    initial, frames = payload
    state = dict(initial)
    target = None
    known = set()
    fresh = reused = 0
    for (changes, items), page in zip(frames, replies):
        state.update(changes)
        shown = [i for i, badge in zip(items, page) if badge]
        fresh += len(shown)
        if target != state["sample"]:
            target = state["sample"]
            reused += len(shown)
            known = set(shown)
        else:
            if changes:
                known = {i for i in known if independent(i, state)[1]}
            missing = set(shown) - known
            reused += len(missing)
            known.update(missing)
    return fresh, reused


def hand_example():
    # The first six swatches are greys at, or just outside, badge boundaries.
    shelves = tuple((name, 500 if name == "line00" else 600) for name in _LINES)
    initial = shelves + (("budget", 499), ("finishes", 1), ("stock_only", 1), ("sample", 0))
    stock = 4 << 24
    greys = tuple(stock + 65793 * v for v in (0, 8, 20, 40, 80, 81))
    row = greys + (0, 5 << 24, 12 << 24, stock)
    normal = row * 13
    frames = (
        ((("budget", 500),), normal),
        ((), normal),
        ((("stock_only", 0), ("line01", 500)), normal[::-1]),
        ((("finishes", 3), ("line00", 530)), normal),
        ((("line00", 500),), normal),
        ((("line00", 490), ("line01", 499)), normal),
        ((("sample", 8 * 65793),), normal),
        ((), normal[::-1]),
    )
    filtered = (5, 5, 4, 3, 2, 1, 0, 0, 0, 5)
    all_on = (5, 5, 4, 3, 2, 1, 5, 5, 5, 5)
    moved = (5, 5, 4, 3, 2, 2, 5, 5, 5, 5)
    wanted = (filtered, filtered, (5, 5, 4, 3, 2, 1, 5, 0, 5, 5)[::-1],
              (0, 0, 0, 0, 0, 0, 0, 0, 5, 0), all_on, all_on, moved, moved[::-1])
    verify(exercise((initial, frames)), tuple(page * 13 for page in wanted))


def every_tag():
    initial = tuple((name, 65535) for name in _LINES) + (
        ("budget", 65535), ("finishes", 15), ("stock_only", 0), ("sample", 0xffffff))
    page = tuple((tag << 24) | 0xffffff for tag in range(128))
    alternate = tuple(tag << 24 for tag in range(128))
    frames = (
        ((), page),
        ((("finishes", 0),), page),
        ((("finishes", 5), ("stock_only", 1)), alternate),
        ((("budget", 0), ("line15", 0)), page + alternate),
        ((("line15", 0),), alternate[::-1]),
        ((("budget", 65535), ("stock_only", 0), ("finishes", 15)), page),
        ((("sample", 0),), alternate),
        ((), page[::-1] + alternate),
        ((("sample", 0xffffff),), page),
    )
    got = exercise((initial, frames))
    assert got[0] == got[5] == got[6] == got[-1] == (5,) * 128
    assert got[1] == (0,) * 128


def main():
    title = label()
    assert type(title) is str and title.isascii() and 1 <= len(title) <= 60
    assert all(c.isalnum() or c in " -" for c in title)
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert cases(seed) == jobs and label() == title
        for name, job in jobs.items():
            answer = exercise(job)
            if name in previous:
                old, saved = previous[name]
                assert old != job and saved != answer
                verify(saved, direct(old))
            previous[name] = job, answer
            pages = [items for _, items in job[1]]
            assert any(not edits for edits, _ in job[1])
            assert any(len(set(page)) < len(page) for page in pages)
            assert any(a != b for a, b in zip(answer, answer[1:]))
            unchanged = sum(x == y and u == v
                            for j in range(1, len(pages))
                            for x, y, u, v in zip(pages[j-1], pages[j], answer[j-1], answer[j]))
            print(seed, name, "items", sum(map(len, pages)),
                  "unchanged positions and badges", unchanged, "of", sum(map(len, pages[1:])),
                  "distance counts (fresh, specialist)", colour_work(job, answer))
    hand_example()
    every_tag()
    print("hand example and all 128 tags passed")


if __name__ == "__main__":
    main()
