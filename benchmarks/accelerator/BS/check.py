"""Validate print runs, layout decisions and the specialized gather."""

from collections import Counter
import re

import workload


_LIMIT = 2**63
_LADDER = (16, 20, 24, 28, 32, 36, 40, 48)


def _integer(x):
    assert type(x) is int and -_LIMIT < x < _LIMIT


def _ascii_size(value):
    text = repr(value)
    assert text.isascii() and len(text) <= 1024 * 1024
    return text


def _fields(pairs):
    assert type(pairs) is tuple
    names = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", name)
        assert name not in names
        names.add(name)
        _integer(value)
        if name.startswith("stock"):
            assert 192 <= value <= 960
        elif name.startswith("inset"):
            assert 0 <= value <= 36
        elif name.startswith("inline"):
            assert value in (0, 1)
        else:
            assert name.startswith("icon") and 16 <= value <= 80
    return names


def _verify(payload):
    original = _ascii_size(payload)
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    keys = _fields(initial)
    assert 1 <= len(initial) <= 128
    assert keys == {f"{kind}{i}" for i in range(8)
                    for kind in ("stock", "inset", "inline", "icon")}
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    state = dict(initial)
    expected = []
    counts = Counter()
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert _fields(changes) <= keys
        state.update(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        counts.update(items)
        row = []
        for item in items:
            _integer(item)
            assert 0 <= item < 16384
            raw = workload.score(item, state.__getitem__)
            _integer(raw)
            chosen = workload.post(raw)
            _integer(chosen)
            # Independent check by testing the physical fit of each font.
            t = str(item >> 11)
            width = state["stock" + t] - 2 * state["inset" + t]
            if (item & 1024) and state["inline" + t]:
                width -= state["icon" + t]
            advance = (item & 1023) + 1
            assert raw * advance <= width * 32 < (raw + 1) * advance
            allowed = max((size for size in _LADDER if advance * size <= width * 32),
                          default=0)
            assert chosen == allowed
            row.append(chosen)
        expected.append(tuple(row))
    total = sum(counts.values())
    assert 1024 <= total <= 24000
    expected = tuple(expected)
    for _ in range(2):
        answer = workload.special(payload)
        _ascii_size(answer)
        assert type(answer) is tuple and len(answer) == len(frames)
        for row, direct in zip(answer, expected):
            assert type(row) is tuple and len(row) == len(direct)
            for value in row:
                _integer(value)
            assert row == direct
        assert _ascii_size(payload) == original
    return expected, counts


def _hand_case():
    # 300 usable dots. At 32 units per em, an advance of 200 fits 48 dots
    # exactly. At 201 only 40 dots are available from the supported ladder.
    initial = tuple((kind + str(i), value) for i in range(8)
                    for kind, value in (("stock", 336), ("inset", 18),
                                        ("inline", 0), ("icon", 48)))
    items = (199, 200, 1343, 1423, 1503, 1623, 1624, 2447) * 16
    full = (48, 40, 28, 24, 20, 16, 0, 24) * 16
    narrow = (48, 40, 24, 16, 16, 0, 0, 24) * 16
    edits = ((), (("icon0", 60),), (("inline0", 1),), (),
             (("stock0", 352), ("inset0", 26)), (("inline0", 0),),
             (("inline0", 1), ("icon0", 60)), (("inline0", 0),))
    payload = (initial, tuple((change, items) for change in edits))
    expected, _ = _verify(payload)
    assert expected == (full, full, narrow, narrow, narrow, full, narrow, full)

    values = dict(initial)
    for item, enabled, names in (
            (199, 1, ("stock0", "inset0")),
            (1343, 0, ("stock0", "inset0", "inline0")),
            (1343, 1, ("stock0", "inset0", "inline0", "icon0"))):
        seen = []
        values["inline0"] = enabled

        def read(field):
            seen.append(field)
            return values[field]

        workload.score(item, read)
        assert tuple(seen) == names


def _full_domain():
    # Include every descriptor at least once, with both width extremes.
    fields = []
    for i in range(8):
        fields.extend(((f"stock{i}", 192 if i % 2 else 960),
                       (f"inline{i}", 1), (f"inset{i}", 36 if i % 2 else 0),
                       (f"icon{i}", 80 if i % 2 else 16)))
    frames = tuple(((), tuple(range(i, 16384, 8))) for i in range(8))
    _, counts = _verify((tuple(reversed(fields)), frames))
    assert len(counts) == 16384


def main():
    name = workload.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    assert name.strip() and workload.label() == name
    previous = None
    for seed in (1, 2):
        streams = workload.cases(seed)
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert all(type(key) is str for key in streams)
        assert streams["ordinary"] != streams["adverse"]
        assert streams == workload.cases(seed)
        for mode, payload in streams.items():
            if previous is not None:
                assert previous[mode][0] != payload[0] and previous[mode][1] != payload[1]
            expected, counts = _verify(payload)
            total = sum(counts.values())
            once = sum(v == 1 for v in counts.values())
            popular = sum(v for _, v in counts.most_common(48))
            assert 3000 <= total <= 8000 and once > 1000
            assert (popular * 2 > total) == (mode == "ordinary")
            print(seed, mode, "frames", len(expected), "items", total, "distinct",
                  len(counts), "singletons", once, "top 48 visits", popular)
        assert streams == workload.cases(seed)
        previous = streams
    _hand_case()
    _full_domain()
    print("PASS direct and physical fit, branch reads, hand case and all 16384 descriptors")


if __name__ == "__main__":
    main()
