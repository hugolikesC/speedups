"""Direct replay and an independent whole-block scheduling oracle."""

import re

from workload import cases, label, post, score, special


_DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
_SPACES = ("stage", "studio", "meeting")


def number(value):
    return type(value) is int and abs(value) < 2 ** 63


def plain(values):
    assert type(values) is tuple
    return values


def fields(pairs):
    result = {}
    for pair in plain(pairs):
        assert len(plain(pair)) == 2
        name, value = pair
        assert type(name) is str and re.fullmatch(r"[a-zA-Z0-9_]{1,32}", name)
        assert name not in result and number(value)
        assert 0 <= value <= (2 if name.endswith("_status") else 1440)
        result[name] = value
    return result


def validate(payload):
    assert len(plain(payload)) == 2
    initial, frames = payload
    expected = {day + "_close" for day in _DAYS}
    for day in _DAYS:
        for room in _SPACES:
            for key in ("status", "release", "handover", "reset"):
                expected.add(day + "_" + room + "_" + key)
    assert 1 <= len(initial) <= 128 and set(fields(initial)) == expected
    assert 8 <= len(plain(frames)) <= 48
    total = 0
    for frame in frames:
        assert len(plain(frame)) == 2
        changes, items = frame
        assert set(fields(changes)) <= expected
        assert 8 <= len(plain(items)) <= 2048
        assert all(number(i) and 0 <= i < 252 for i in items)
        total += len(items)
    assert 1024 <= total <= 24000
    assert len(repr(payload).encode("ascii")) <= 1048576
    return total


def missing_blocks(item, state):
    # Place entire quarters one at a time, trying all permitted rooms.
    day = _DAYS[item // 36]
    kind = item % 36 // 12
    requested = item % 12 + 1
    options = ((("stage", 30),),
               (("stage", 10), ("studio", 20)),
               (("studio", 5), ("meeting", 10)))[kind]
    best = 0
    for space, setup in options:
        room = day + "_" + space
        flag = state[room + "_status"]
        if flag == 0:
            continue
        finish = state[room + "_release"] + setup
        limit = state[day + "_close"] if flag == 1 else state[room + "_handover"]
        reset = 0 if flag == 1 else state[room + "_reset"]
        for q in range(1, requested + 1):
            finish += 15
            if finish + reset > limit:
                break
            best = max(best, q)
    return requested - best


def verify(payload, mode=None):
    total = validate(payload)
    initial, frames = payload
    state = dict(initial)
    expected = []
    prior = None
    previous_items = None
    direct_windows = built_windows = changed_rows = unchanged = 0

    def read(field):
        nonlocal direct_windows
        if field.endswith("_status"):
            direct_windows += 1
        return state[field]

    for changes, items in frames:
        days = {field[:3] for field, value in changes if state[field] != value}
        built_windows += 3 * (7 if prior is None else len(days))
        state.update(changes)
        answers = []
        for item in items:
            raw = score(item, read)
            assert number(raw) and 0 <= raw <= 180
            answer = post(raw)
            assert number(answer) and answer == missing_blocks(item, state)
            answers.append(answer)
        expected.append(tuple(answers))

        # The largest request determines a group's entire response profile.
        profile = tuple(missing_blocks(i, state) for i in range(11, 252, 12))
        changed_rows += 21 if prior is None else sum(x != y for x, y in zip(profile, prior))
        if profile == prior and previous_items == items:
            unchanged += 1
            assert expected[-1] == expected[-2]
        prior, previous_items = profile, items

    actual = special(payload)
    assert len(plain(actual)) == len(frames)
    for reply, answer in zip(actual, expected):
        assert len(plain(reply)) == len(answer) and all(number(x) for x in reply)
        assert reply == answer, (reply, answer)
    assert len(repr(actual).encode("ascii")) <= 1048576
    if mode is not None:
        print(mode, "frames", len(frames), "items", total,
              "direct room evaluations", direct_windows, "day rebuild room evaluations",
              built_windows, "profile writes", changed_rows, "reusable replies", unchanged)
    return actual


def edges():
    data = {}
    for day in _DAYS:
        data[day + "_close"] = 1200
        for room in _SPACES:
            prefix = day + "_" + room
            data[prefix + "_status"] = 0
            data[prefix + "_release"] = 1080
            data[prefix + "_handover"] = 1200
            data[prefix + "_reset"] = 15
    data.update(mon_stage_status=1, mon_studio_status=2, mon_meeting_status=1,
                mon_meeting_release=1050)
    short = (5, 6, 11, 17, 19, 33, 35, 19, 36)
    every = tuple(range(252))
    frames = (
        ((), short),
        ((("mon_stage_handover", 1155),), short),
        ((("mon_stage_status", 2),), short),
        ((("mon_studio_status", 0),), short),
        ((("mon_meeting_status", 0),), short[::-1]),
        ((), every),
        ((("mon_stage_status", 1), ("mon_close", 1124)), every[::-1]),
        ((("mon_close", 1125), ("sun_meeting_status", 1),
          ("sun_meeting_release", 0), ("sun_close", 1440)), every),
        ((("sun_close", 1440), ("mon_stage_release", 1440),
          ("mon_studio_status", 2), ("mon_studio_reset", 1440)), every),
    )
    initial = tuple(reversed(tuple(data.items())))
    answers = verify((initial, frames))
    assert answers[:5] == (
        (0, 1, 6, 0, 1, 1, 3, 1, 1),
        (0, 1, 6, 0, 1, 1, 3, 1, 1),
        (4, 5, 10, 1, 3, 1, 3, 3, 1),
        (4, 5, 10, 3, 5, 1, 3, 5, 1),
        (4, 5, 10, 3, 5, 10, 12, 5, 1)[::-1],
    )
    assert answers[6][-1] == 1 and answers[7][0] == 0
    assert answers[7][-1] == 0 and answers[8][0] == 1

    seen = []

    def read(field):
        seen.append(field)
        return data[field]

    assert score(17, read) == 0
    assert "mon_close" in seen and "mon_studio_status" not in seen
    data.update(mon_stage_status=2, mon_stage_handover=1155)
    seen.clear()
    assert score(17, read) == 5
    assert "mon_close" not in seen and "mon_studio_status" in seen
    data["mon_studio_status"] = 0
    seen.clear()
    assert score(17, read) == 40 and "mon_studio_release" not in seen
    assert tuple(post(x) for x in (0, 1, 14, 15, 16, 180)) == (0, 1, 1, 1, 2, 12)


def main():
    title = label()
    assert type(title) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", title)
    previous = {}
    held = []
    for seed in (1, 2):
        streams = cases(seed)
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert streams == cases(seed)
        for mode, payload in streams.items():
            assert payload != previous.get(mode)
            answer = verify(payload, f"seed {seed} {mode}")
            previous[mode] = payload
            held.append((payload, answer))
        assert streams == cases(seed)
    edges()
    for payload, saved in reversed(held):
        assert saved == special(payload)
    print("PASS budgets, two oracles, ordered frames, dependency changes,"
          " all 252 codes, duplicate items and retained replies")


if __name__ == "__main__":
    main()
