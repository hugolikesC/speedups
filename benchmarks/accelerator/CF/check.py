"""Check the complete sequence of ranked tile positions with fresh evaluations."""

import re

import workload


def integer(x):
    assert type(x) is int and abs(x) < 2**63


def bounds():
    limits = {"camera": (0, 3), "lighting": (0, 2)}
    limits.update((field, (0, 31)) for field in workload._MATERIALS)
    limits.update((field, (0, 255)) for field in workload._INKS)
    for group in workload._LIGHTS:
        limits.update((field, (-128, 127)) for field in group)
    assert len(limits) == 65
    return limits


def fields(entries, limits):
    assert type(entries) is tuple
    seen = set()
    for pair in entries:
        assert type(pair) is tuple and len(pair) == 2
        key, val = pair
        assert type(key) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", key)
        assert key in limits and key not in seen
        integer(val)
        low, high = limits[key]
        assert low <= val <= high
        seen.add(key)
    return seen


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    assert len(repr(payload).encode("ascii")) <= 1 << 20
    initial, frames = payload
    limits = bounds()
    assert 1 <= len(initial) <= 128 and fields(initial, limits) == set(limits)
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    limit = workload.k()
    integer(limit)
    count = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        fields(changes, limits)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert 1 <= limit <= min(256, len(items))
        for item in items:
            integer(item)
            assert 0 <= item <= 255
        count += len(items)
    assert 1024 <= count <= 24000
    return count


def face_minimum(code, state):
    # Enumerate visible faces independently of the block construction.
    walls, material = divmod(code, 16)
    tone = state[workload._INKS[state[workload._MATERIALS[material]]]]
    lights = workload._LIGHTS[state["lighting"]]
    values = [tone + state[lights[0]]]
    for side in range(4):
        if (side - state["camera"]) % 4 < 2 and walls & (1 << side):
            values.append(tone + state[lights[side + 1]])
    return min(values)


def direct(payload):
    initial, frames = payload
    state = dict(initial)
    outputs = []
    previous_paths = {}
    redirected = repeats = 0
    for changes, items in frames:
        state.update(changes)
        scores = []
        paths = {}
        for item in items:
            trace = []

            def read(key):
                trace.append(key)
                return state[key]

            raw = workload.score(item, read)
            integer(raw)
            assert raw == face_minimum(item, state)
            grade = workload.post(raw)
            integer(grade)
            assert grade == max(0, min(15, 15 - raw // 16))
            scores.append(grade)
            paths[item] = tuple(trace)
        redirected += sum(paths[i] != previous_paths[i] for i in paths if i in previous_paths)
        repeats += len(items) - len(paths)
        previous_paths = paths
        order = sorted(range(len(items)), key=lambda i: (-scores[i], i))
        outputs.append(tuple(order[:workload.k()]))
    return tuple(outputs), redirected, repeats


def exact(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    assert len(repr(got).encode("ascii")) <= 1 << 20
    for frame, wanted in zip(got, expected):
        assert type(frame) is tuple and len(frame) == workload.k()
        for pos in frame:
            integer(pos)
        assert frame == wanted, (frame, wanted)


def check(payload, name=None, manual=None):
    size = validate(payload)
    before = repr(payload)
    wanted, redirected, repeats = direct(payload)
    if manual is not None:
        exact(wanted, manual)
    actual = workload.special(payload)
    exact(actual, wanted)
    if name is not None:
        initial, frames = payload
        prefix = initial, frames[:8]
        validate(prefix)
        exact(workload.special(prefix), wanted[:8])
        changed = sum(a != b for a, b in zip(actual, actual[1:]))
        assert changed and redirected and repeats
        print(name, dict(frames=len(frames), items=size, fields=len(initial),
              replacements=sum(len(c) for c, _ in frames), duplicate_positions=repeats,
              redirected_reads=redirected, changed_rankings=changed))
    assert before == repr(payload)
    return actual, wanted


def example():
    state = dict.fromkeys(bounds(), 0)
    for i, material in enumerate(workload._MATERIALS):
        state[material] = i
    state.update(ink0=224, ink1=97, ink2=110, ink3=16,
                 day_n=-32, day_e=-16, day_s=-48, day_w=-8)
    sample = (1, 2, 17, 33, 65, 129, 49, 17, 18, 34)
    view = sample + (0,) * 118
    frames = (((), view), ((("day_w", -64),), view), ((("camera", 3),), view),
              ((("paver", 3),), view), ((("ink1", 240),), view),
              ((("ink3", 224),), view), ((("lighting", 1),), view),
              ((), sample[::-1] + (0,) * 118))
    # Positions 2 and 7 are duplicates. Raw brightnesses 97 and 110 share a grade.
    a = (2, 6, 7, 8, 3, 9, 0, 1)
    b = (5, 2, 6, 7, 8, 0, 1, 3)
    c = (2, 5, 6, 7, 0, 3, 4, 8)
    d = (8, 1, 9, 5, 2, 6, 7, 0)
    e = (1, 8, 9, 0, 2, 3, 4, 5)
    f = (0, 1, 8, 2, 3, 4, 5, 6)
    check((tuple(state.items()), frames), manual=(a, a, b, c, c, d, e, f))


def all_codes():
    state = dict.fromkeys(bounds(), 0)
    for i, material in enumerate(workload._MATERIALS):
        state[material] = i * 2 + 1
    for i, key in enumerate(workload._INKS):
        state[key] = 17 * (i // 2)
    for group, values in zip(workload._LIGHTS, ((127, 0, -128, 61, -38),
                                                (4, -3, -45, 0, -15),
                                                (-128, 16, 127, 0, -64))):
        state.update(zip(group, values))
    initial = tuple(reversed(tuple(state.items())))
    frames = []
    ramp = bytes(workload.post(v) for v in range(-128, 383))
    for profile in range(3):
        for camera in range(4):
            changes = (("camera", camera), ("lighting", profile))
            state.update(changes)
            groups = workload._lookup(state, ramp)
            assert groups == bytes(workload.post(face_minimum(i, state)) for i in range(256))
            codes = tuple((i * 197 + 19 * camera) % 256 for i in range(256))
            frames.append((changes, codes))
    frames.extend((((), (255,) * 8), ((), (0,) * 2048)))
    check((initial, tuple(frames)))


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    assert workload.k() == 8
    held = []
    prior = {}
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        for name, payload in cases.items():
            assert prior.get(name) != payload
            held.append(check(payload, (seed, name)))
        prior = cases
    example()
    all_codes()
    for actual, expected in held:
        exact(actual, expected)
    print("PASS including hand example and all 256 codes in 12 views")


if __name__ == "__main__":
    main()
