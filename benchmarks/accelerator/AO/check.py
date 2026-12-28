"""Validate the full meter-report pipeline and a second integer specification."""

import re

import workload


def _integer(value):
    assert type(value) is int and abs(value) < (1 << 63)


def _fields(pairs):
    assert type(pairs) is tuple
    keys = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        key, value = pair
        assert type(key) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", key)
        assert key not in keys
        keys.add(key)
        _integer(value)
    return keys


def _bounds(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    keys = _fields(initial)
    assert 1 <= len(initial) <= 128 and keys == {"shift_wh", "import_wh", "export_wh"}
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    settings = dict(initial)
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert _fields(changes) <= keys
        assert settings["import_wh"] > 0 and settings["export_wh"] >= 0
        settings.update(changes)
        assert settings["import_wh"] > 0 and settings["export_wh"] >= 0
        assert type(items) is tuple and 8 <= len(items) <= 2048
        for x in items:
            _integer(x)
        total += len(items)
    assert 1024 <= total <= 24000
    assert len(repr(payload).encode("ascii")) <= 1 << 20


def _color(item, state):
    # Test percentages by cross multiplication, without the per-mille step
    # or a binary search. This also checks rounding at negative limits.
    net = item + state["shift_wh"]
    reference = state["import_wh"]
    if net < 0 and state["export_wh"]:
        reference = state["export_wh"]
    steps = sum(100 * abs(net) >= p * reference for p in (5, 25, 50, 75, 100))
    return -steps if net < 0 else steps


def _direct(payload):
    initial, frames = payload
    state = dict(initial)
    result = []
    exposures = raw_changes = color_changes = 0
    prior_items = None
    for changes, items in frames:
        state.update(changes)
        raw = tuple(workload.score(item, state.__getitem__) for item in items)
        reply = tuple(workload.post(x) for x in raw)
        for i, item in enumerate(items):
            _integer(raw[i])
            _integer(reply[i])
            assert reply[i] == _color(item, state)
        if items == prior_items and len(changes) == 1 and changes[0][0] == "shift_wh":
            exposures += len(items)
            raw_changes += sum(a != b for a, b in zip(prior_raw, raw))
            color_changes += sum(a != b for a, b in zip(result[-1], reply))
        prior_items, prior_raw = items, raw
        result.append(reply)
    return tuple(result), (exposures, raw_changes, color_changes)


def _verify(payload):
    _bounds(payload)
    expected, counts = _direct(payload)
    actual = workload.special(payload)
    assert type(actual) is tuple and len(actual) == len(payload[1])
    for frame in actual:
        assert type(frame) is tuple
        for x in frame:
            _integer(x)
    assert len(repr(actual).encode("ascii")) <= 1 << 20
    assert actual == expected
    return actual, counts


def _hand():
    initial = (("shift_wh", 0), ("import_wh", 1000), ("export_wh", 0))
    readings = (-1000, -999, -250, -50, -49, 0, 49, 50, 250, 999, 1000, 50)
    linked = (-5, -4, -2, -1, 0, 0, 0, 1, 2, 4, 5, 1)
    adjusted = (-5, -5, -5, 0, 0, 1, 1, 1, 2, 5, 5, 1)
    # Repeat the hand-checked strip to stay within the complete job bounds.
    pages = readings * 11
    separate = (("shift_wh", 50), ("export_wh", 200))
    restore = (("export_wh", 0), ("shift_wh", 0))
    frames = tuple((changes, pages) for changes in
                   ((), separate, (), restore, restore, separate, restore, ()))
    wanted = (linked, adjusted, adjusted, linked, linked, adjusted, linked, linked)
    got, _ = _verify((initial, frames))
    assert got == tuple(row * 11 for row in wanted)

    calls = []
    config = dict(initial)

    def read(key):
        calls.append(key)
        return config[key]

    for x, fields in ((0, ("shift_wh",)), (1, ("shift_wh", "import_wh")),
                      (-1, ("shift_wh", "export_wh", "import_wh"))):
        calls.clear()
        workload.score(x, read)
        assert tuple(calls) == fields
    config["export_wh"] = 200
    calls.clear()
    assert workload.score(-1, read) == -5
    assert calls == ["shift_wh", "export_wh"]


def _boundaries():
    # Tiny references collapse multiple levels at one input integer. Large
    # shifts can move all points across the entire palette in one frame.
    items = tuple(range(-64, 65)) + (-1, 0, 1)
    initial = (("export_wh", 0), ("import_wh", 100), ("shift_wh", 17))
    frames = []
    for incoming in (1, 2, 7, 19):
        for outgoing in (0, 1, 5, 21):
            for shift in (-1000, 0, 1000):
                changes = (("import_wh", incoming), ("shift_wh", shift), ("export_wh", outgoing))
                page = items if incoming % 2 else items[::-1]
                frames.append((changes, page))
    _verify((initial, tuple(frames)))


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,60}", label)
    _hand()
    _boundaries()
    saved = []
    prior = {}
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        for name, payload in cases.items():
            answer, counts = _verify(payload)
            if name in prior:
                old_payload, old_answer = prior[name]
                assert payload != old_payload and answer != old_answer
            prior[name] = payload, answer
            saved.append((payload, answer))
            print(f"seed {seed} {name} | {len(answer)} frames, {sum(map(len, answer))} items | "
                  f"shift-only revisits {counts[0]}, changed scores {counts[1]}, changed colors {counts[2]}")
        assert cases == workload.cases(seed)
    for payload, answer in saved:
        assert answer == _direct(payload)[0]


if __name__ == "__main__":
    main()
