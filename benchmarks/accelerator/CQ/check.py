"""Check every furniture estimate, raw minutes, dependency branch and slot."""

import re

import workload


NAMES = ("frame", "drawer", "shelf", "door", "leg", "trim", "fitting", "seat")


def bounded(value):
    return type(value) is int and abs(value) < 2**63


def verify_fields(pairs, names):
    assert type(pairs) is tuple
    seen = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and re.fullmatch("[A-Za-z0-9_]{1,32}", name)
        assert name in names and name not in seen and bounded(value)
        if name.endswith("_crew"):
            assert (1 if name == "relief_crew" else 0) <= value <= 4
        elif name == "cart_minutes":
            assert 0 <= value <= 30
        else:
            assert 0 <= value <= 1440
        seen.add(name)


def fresh(state, item):
    family = NAMES[item // 32]
    team = state[family + "_crew"]
    kit = state[family + "_kit"]
    if not team:
        team = state["relief_crew"]
        kit += state["cart_minutes"]
        family = "relief"
    ready = max(kit, state[family + "_free"])
    work = 5 * (1 + item % 32)
    minute = workload.score(item, state.__getitem__)
    assert bounded(minute) and (minute - 1 - ready) * team < work <= (minute - ready) * team
    slot = workload.post(minute)
    assert bounded(slot) and 15 * (slot - 1) < minute <= 15 * slot
    return slot


def check(title, payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert 1 <= len(initial) <= 128 and type(frames) is tuple and 8 <= len(frames) <= 48
    names = {s + tail for s in NAMES for tail in ("_crew", "_free", "_kit")}
    names.update(("relief_crew", "relief_free", "cart_minutes"))
    verify_fields(initial, names)
    state = dict(initial)
    assert set(state) == names
    assert len(repr(payload).encode("ascii")) <= 2**20
    expected = []
    replacements = total = unchanged = revised = 0
    previous = ()
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        verify_fields(changes, names)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert all(bounded(i) and 0 <= i < 256 for i in items)
        state.update(changes)
        reply = tuple(fresh(state, i) for i in items)
        if previous:
            for i, (old, new) in enumerate(zip(previous, items)):
                if old == new:
                    unchanged += 1
                    revised += expected[-1][i] != reply[i]
        previous = items
        expected.append(reply)
        replacements += len(changes)
        total += len(items)
    assert 1024 <= total <= 24000
    got = workload.special(payload)
    assert type(got) is tuple and all(type(row) is tuple for row in got)
    assert all(bounded(v) for row in got for v in row)
    assert len(repr(got).encode("ascii")) <= 2**20
    assert got == tuple(expected), title
    if len(frames) > 8:
        assert workload.special((initial, frames[:8])) == got[:8]
    print(title, f"frames={len(frames)} items={total} field_writes={replacements}",
          f"same_item_positions={unchanged} changed_slots_at_same_item={revised}")
    return got, tuple(expected)


def fixture():
    fields = []
    for name in NAMES:
        fields.extend(((name + "_crew", 1), (name + "_kit", 0), (name + "_free", 0)))
    return tuple(fields) + (("relief_crew", 2), ("relief_free", 21), ("cart_minutes", 5))


def hand_checked():
    # Repeat eight entries only to reach the minimum legal payload size.
    row = (0, 1, 2, 3, 31, 32, 35, 255)
    edits = (
        (),
        (("frame_free", 1),),
        (("frame_kit", 12), ("frame_crew", 0)),
        (("frame_free", 45),),
        (("relief_free", 10), ("cart_minutes", 8), ("relief_crew", 3)),
        (("frame_crew", 2), ("drawer_crew", 0), ("relief_free", 29)),
        (("seat_kit", 1440), ("seat_crew", 0), ("cart_minutes", 30),
         ("relief_free", 1440), ("relief_crew", 1)),
        (("frame_free", 45),),
    )
    manual = (
        (1, 1, 1, 2, 11, 1, 2, 11),
        (1, 1, 2, 2, 11, 1, 2, 11),
        (2, 2, 2, 3, 7, 1, 2, 11),
        (2, 2, 2, 3, 7, 1, 2, 11),
        (2, 2, 2, 2, 5, 1, 2, 11),
        (4, 4, 4, 4, 9, 3, 3, 11),
        (4, 4, 4, 4, 9, 97, 98, 109),
        (109, 98, 97, 9, 4, 4, 4, 4),
    )
    frames = tuple((changes, (row if j < 7 else row[::-1]) * 16)
                   for j, changes in enumerate(edits))
    result, _ = check("hand", (fixture(), frames))
    assert result == tuple(answer * 16 for answer in manual)


def boundaries():
    # All ticket codes, every minute within a quarter hour, crews 1..4.
    staffing = tuple((name + "_crew", i + 1 if i < 4 else 0)
                     for i, name in enumerate(NAMES))
    frames = []
    for minute in range(15):
        updates = tuple((name + "_free", minute) for name in NAMES[:4])
        changes = (staffing if minute == 0 else ()) + updates + (
            ("relief_crew", minute % 4 + 1), ("cart_minutes", minute),
            ("relief_free", 0))
        frames.append((changes, tuple(range(256))))
    frames.append(((), tuple(range(255, -1, -1)) * 8))
    check("boundaries", (fixture()[::-1], tuple(frames)))


def dependencies():
    state = dict(fixture())
    fields = []

    def read(name):
        fields.append(name)
        return state[name]

    for i, name in enumerate(NAMES):
        crew = name + "_crew"
        kit = name + "_kit"
        for workers in (1, 0, 2):
            state[crew] = workers
            local = (name + "_free",)
            fallback = ("relief_crew", "relief_free", "cart_minutes")
            expected = (crew, kit) + (local if workers else fallback)
            for units in range(32):
                fields.clear()
                workload.score(i * 32 + units, read)
                assert tuple(fields) == expected


def main():
    name = workload.label()
    assert type(name) is str and re.fullmatch("[a-zA-Z0-9 -]{1,60}", name)
    saved = []
    previous = None
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        for profile, payload in cases.items():
            if previous is not None:
                assert all(a != b for a, b in zip(previous[profile], payload))
            saved.append(check(f"seed={seed} {profile}", payload))
        previous = cases
    hand_checked()
    boundaries()
    dependencies()
    assert all(reply == expected for reply, expected in saved)
    print("PASS for bounds, replay, raw minutes, slots, field reads, prefixes and retained replies")


if __name__ == "__main__":
    main()
