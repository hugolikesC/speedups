"""Fresh full ranking, boundary cases and payload contract checks."""

import re

import workload as w


def _integer(value):
    assert type(value) is int and abs(value) < 2**63


def _pairs(pairs):
    assert type(pairs) is tuple
    names = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        field, value = pair
        assert type(field) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", field)
        assert field not in names
        names.add(field)
        _integer(value)
        assert value >= 0
        if field.startswith("lines_"):
            assert value > 0


def _fits(value):
    assert len(repr(value).encode("ascii")) <= 1024 * 1024


def _direct(items, state):
    priorities = []
    for item in items:
        _integer(item)
        assert item >= 0
        family, rest = divmod(item, 4096)
        target, count = divmod(rest, 64)
        excess = max(0, state[f"sold_{family}"] - state[f"plan_{family}"])
        units, remainder = divmod(excess, state[f"lines_{family}"])
        expected = target + min(12, units + int(remainder != 0)) - count
        raw = w.score(item, state.__getitem__)
        priority = w.post(raw)
        _integer(raw)
        _integer(priority)
        assert raw == expected and priority == (max(expected, 0) + 5) // 6
        priorities.append(priority)
    order = sorted(range(len(items)), key=lambda i: (-priorities[i], i))
    return tuple(order[:w.k()])


def _verify(payload, small=False):
    assert type(payload) is tuple and len(payload) == 2
    before = repr(payload)
    _fits(payload)
    initial, frames = payload
    _pairs(initial)
    assert 1 <= len(initial) <= 128
    state = dict(initial)
    for name in state:
        field, ident = name.split("_")
        assert field in ("sold", "plan", "lines") and str(int(ident)) == ident
        assert all(f"{f}_{ident}" in state for f in ("sold", "plan", "lines"))
    assert type(frames) is tuple
    if not small:
        assert 8 <= len(frames) <= 48
    total = 0
    expected = []
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        _pairs(changes)
        assert all(field in state for field, _ in changes)
        state.update(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert 1 <= w.k() <= min(256, len(items))
        total += len(items)
        expected.append(_direct(items, state))
    if not small:
        assert 1024 <= total <= 24000
    actual = w.special(payload)
    assert type(actual) is tuple and len(actual) == len(frames)
    _fits(actual)
    for j, (answer, wanted) in enumerate(zip(actual, expected)):
        assert type(answer) is tuple and len(answer) == w.k()
        assert len(set(answer)) == w.k()
        for position in answer:
            _integer(position)
            assert 0 <= position < len(frames[j][1])
        assert answer == wanted, (j, answer, wanted)
    assert repr(payload) == before
    return actual, total


def _item(family, gap):
    return family * 4096 + max(gap, 0) * 64 + max(-gap, 0)


def _example():
    initial = (("plan_7", 100), ("sold_2", 90), ("plan_2", 90),
               ("sold_7", 106), ("lines_2", 10), ("lines_7", 4))
    gaps = (12, 10, 13, 11, 0, -1, 1, 16, 12, -2, 7, 11)
    board = tuple(_item(2 if i % 2 == 0 else 7, gap) for i, gap in enumerate(gaps))
    empty = (_item(2, -30),) * 12
    one = empty[:-1] + (_item(7, 7),)
    frames = (
        ((), board),
        ((("sold_2", 101),), board),
        ((("sold_2", 90), ("plan_7", 110), ("sold_7", 107)), board),
        ((), one),
        ((("sold_2", 1000),), one),
        ((), empty),
        ((("sold_2", 90),), empty),
    )
    answer, _ = _verify((initial, frames), small=True)
    assert answer == (
        (2, 3, 7, 11, 0, 1, 8, 10),
        (0, 2, 3, 7, 8, 11, 1, 10),
        (2, 7, 0, 1, 3, 8, 10, 11),
        (11, 0, 1, 2, 3, 4, 5, 6),
        (11, 0, 1, 2, 3, 4, 5, 6),
        tuple(range(8)), tuple(range(8)),
    )


def _sweep():
    # Sparse family identifiers, every possible base gap, a single crowded
    # residue, and late positive tickets competing with early zeroes.
    all_gaps = tuple(_item(f, gap) for gap in range(-63, 64) for f in (2, 91))
    crowded = tuple(_item(f, gap) for gap in (-7, -1, 5, 11, 17, 23)
                    for _ in range(12) for f in (91, 2))
    rare = (_item(91, -12),) * 120 + tuple(
        _item(f, gap) for gap in (-11, -6, -1, 0) for f in (2, 91))
    initial = (("sold_91", 0), ("sold_2", 0), ("plan_91", 50),
               ("plan_2", 50), ("lines_91", 200), ("lines_2", 200))
    for items in (all_gaps, crowded, rare):
        for offset in range(13):
            frames = []
            for b in range(13):
                a = (offset + 5 * b) % 13
                count = 180 + b
                changes = (("sold_2", 50 + a * 200),
                           ("sold_91", 50 + max(0, b * count - 1)),
                           ("lines_91", count))
                frames.append((changes, items))
            _verify((initial, tuple(frames)))


def _cutoff():
    # Family 91 improves while the first eight tickets remain unbeatable.
    # Its updated entries must be available when family 2 drops below it.
    initial = (("plan_2", 0), ("sold_2", 1200), ("lines_2", 100),
               ("plan_91", 0), ("sold_91", 0), ("lines_91", 100),
               ("plan_3", 0), ("sold_3", 0), ("lines_3", 2048))
    board = ((_item(2, 12),) * 8 + (_item(91, 7),) * 8
             + (_item(3, 18),) * 8 + (_item(3, -12),) * 2024)
    frames = (((), board),
              ((("sold_91", 1),), board),
              ((("sold_91", 600),), board),
              ((("sold_2", 0),), board),
              ((), board[:8]),
              ((("lines_91", 200),), board[:8]),
              ((), board),
              ((), board[::-1]))
    answers, _ = _verify((initial, frames))
    assert answers[:3] == (tuple(range(8)),) * 3
    assert answers[3] == tuple(range(8, 16))


def _dependencies():
    # The list of active products is irrelevant at or below plan.
    calls = []
    values = {"plan_9": 20, "lines_9": 4}

    def read(field):
        calls.append(field)
        return values[field]

    for sold, allowance in ((19, 0), (20, 0), (21, 1), (24, 1), (25, 2), (100, 12)):
        values["sold_9"] = sold
        calls.clear()
        assert w.score(_item(9, -2), read) == allowance - 2
        assert calls == ["sold_9", "plan_9"] + (["lines_9"] if sold > 20 else [])


def main():
    assert type(w.label()) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", w.label())
    assert type(w.k()) is int and w.k() == 8
    previous = saved = None
    for seed in (1, 2):
        streams = w.cases(seed)
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert streams == w.cases(seed)
        assert streams["ordinary"] != streams["adverse"]
        for name, payload in streams.items():
            if previous is not None:
                assert payload[0] != previous[name][0] and payload[1] != previous[name][1]
            answer, total = _verify(payload)
            assert 3000 <= total <= 8000
            assert w.special(payload) == answer
            print(f"seed {seed} {name}  {len(answer)} frames  {total} tickets"
                  f"  {len(set(answer))} distinct rankings")
        if seed == 1:
            saved = answer, repr(answer)
        previous = streams
    _example()
    _sweep()
    _cutoff()
    _dependencies()
    assert repr(saved[0]) == saved[1]
    print("OK  hand example, 169 allowance pairs on three boards, cutoff and reads")


if __name__ == "__main__":
    main()
