"""Check ordered WATCH outputs and the underlying catalogue rules."""

import re

import workload


VIEWS = ("proof", "layout", "finish")


def integer(value):
    return type(value) is int and abs(value) < 2**63


def settings(pairs):
    assert type(pairs) is tuple
    result = {}
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and re.fullmatch(r"[a-zA-Z0-9_]{1,32}", name)
        assert name not in result and integer(value)
        if name == "view":
            assert 0 <= value < 3
        elif name.endswith(("_require", "_hide")):
            assert 0 <= value <= 255
        else:
            assert value in (0, 1)
        result[name] = value
    return result


def unpack(item):
    assert integer(item) and item >= 0
    rest, tags = divmod(item, 256)
    rest, taken = divmod(rest, 16384)
    serial, imported = divmod(rest, 16384)
    assert 0 <= taken <= imported <= 10080 and imported >= 1
    return tags, taken, imported


def direct(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    state = settings(initial)
    assert 1 <= len(state) <= 128
    fields = {prefix + "_" + suffix for prefix in VIEWS
              for suffix in ("require", "hide", "import", "oldest")}
    assert state.keys() == fields | {"view"}
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    outputs, sheets, variants = [], set(), set()
    total = reads = hidden = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        delta = settings(changes)
        assert delta.keys() <= state.keys()
        state.update(delta)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        prefix = VIEWS[state["view"]] + "_"
        need, omit, basis, reverse = (state[prefix + name]
                                      for name in ("require", "hide", "import", "oldest"))
        row = []
        for item in items:
            tags, taken, imported = unpack(item)
            observed = []

            def read(field):
                assert type(field) is str and field in state
                observed.append(field)
                return state[field]

            # Evaluate both public functions afresh for every position.
            raw = workload.score(item, read)
            assert integer(raw)
            key = workload.post(raw)
            assert integer(key)

            # Independent interpretation in zero-based minutes and hours.
            if (need & ~tags) or (omit & tags):
                assert (raw, key) == (-1, 0)
                hidden += 1
            else:
                minute = (imported if basis or taken == 0 else taken) - 1
                hour = minute // 60
                assert raw == (10079 - minute if reverse else minute)
                assert key == (168 - hour if reverse else hour + 1)
            assert observed[0] == "view"
            assert all(name.startswith(prefix) for name in observed[1:])
            reads += len(observed)
            row.append(key)
        sheets.add(items)
        variants.add((items, need, omit, basis, reverse))
        total += len(items)
        outputs.append(tuple(row))
    assert 1024 <= total <= 24000
    return tuple(outputs), (len(frames), total, reads, hidden, len(sheets), len(variants))


def verify(answer, expected):
    assert type(answer) is tuple
    assert all(type(row) is tuple and all(map(integer, row)) for row in answer)
    assert len(repr(answer).encode("ascii")) <= 1048576
    assert answer == expected


def check(payload, saved, known=None):
    original = repr(payload).encode("ascii")
    assert len(original) <= 1048576
    expected, counts = direct(payload)
    if known is not None:
        verify(expected, known)
    answer = workload.special(payload)
    verify(answer, expected)
    assert repr(payload).encode("ascii") == original
    saved.append((answer, expected))
    return counts, answer


def initial():
    return (("view", 0),
            ("proof_require", 0), ("proof_hide", 128),
            ("proof_import", 0), ("proof_oldest", 0),
            ("layout_require", 64), ("layout_hide", 2),
            ("layout_import", 1), ("layout_oldest", 1),
            ("finish_require", 1), ("finish_hide", 0),
            ("finish_import", 0), ("finish_oldest", 0))


def pack(number, tags, capture, imported):
    return ((number * 16384 + imported) * 16384 + capture) * 256 + tags


def hand_example(saved):
    # Eight tile positions, including one repeat, one reject, one missing
    # capture time, and both endpoints of the week.
    c = pack(3, 3, 61, 121)
    strip = (pack(1, 1, 1, 1), pack(2, 2, 60, 61), c, pack(4, 128, 121, 181),
             pack(5, 67, 0, 10080), pack(6, 0, 10080, 10080),
             pack(7, 64, 120, 180), c)
    changes = (
        (),
        (("proof_require", 1),),
        (("view", 1), ("proof_import", 1)),
        (("view", 0),),
        (("proof_oldest", 1), ("proof_require", 0), ("proof_hide", 0)),
        (("proof_require", 1), ("proof_hide", 1)),
        (("view", 2),),
        (("view", 0), ("proof_import", 0), ("proof_oldest", 0),
         ("proof_require", 0), ("proof_hide", 128)),
        (("view", 1), ("layout_hide", 0)),
        (("layout_require", 64),),
    )
    expected = (
        (1, 1, 2, 0, 168, 168, 2, 2),
        (1, 0, 2, 0, 168, 0, 0, 2),
        (0, 0, 0, 0, 0, 0, 166, 0),
        (1, 0, 3, 0, 168, 0, 0, 3),
        (168, 167, 166, 165, 1, 1, 166, 166),
        (0, 0, 0, 0, 0, 0, 0, 0),
        (1, 0, 2, 0, 168, 0, 0, 2),
        (1, 1, 2, 0, 168, 168, 2, 2),
        (0, 0, 0, 0, 1, 0, 166, 0),
        (0, 166, 0, 1, 0, 0, 0, 0),
    )
    # Repeat the hand-calculated strip to meet the full payload budget.
    frames = tuple((delta, (strip if i < 9 else strip[::-1]) * 16)
                   for i, delta in enumerate(changes))
    check((initial(), frames), saved, tuple(row * 16 for row in expected))


def boundaries(saved):
    photos = tuple(pack(i, i, 61, 181) for i in range(256))
    frames = []
    for i in range(8):
        bit = 1 << i
        for required, excluded in ((bit, 0), (0, bit), (bit, bit)):
            frames.append(((("proof_require", required), ("proof_hide", excluded)), photos))
    times = tuple(pack((1 << 27) - 1 - minute, 0, minute, 10080)
                  for h in range(168) for minute in (60 * h + 1, 60 * h + 60))
    for clock in (0, 1):
        for oldest in (0, 1):
            frames.append(((("proof_require", 0), ("proof_hide", 0),
                            ("proof_import", clock), ("proof_oldest", oldest)), times))
    check((initial(), tuple(frames)), saved)


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,60}", label)
    print(label)
    print("seed case frames items reads hidden sheets sheet_variants")
    saved = []
    prior = {}
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        for name, payload in cases.items():
            counts, answer = check(payload, saved)
            if name in prior:
                old, previous = prior[name]
                assert old != payload and previous != answer
            prior[name] = payload, answer
            # Replay the prefix on its own. Later changes cannot affect it.
            initial_state, frames = payload
            check((initial_state, frames[:16]), saved, answer[:16])
            print(seed, name, *counts)
    hand_example(saved)
    boundaries(saved)
    for answer, expected in reversed(saved):
        verify(answer, expected)
    print("hand example, tag and hour boundaries, retained results", len(saved), "passed")


if __name__ == "__main__":
    main()
