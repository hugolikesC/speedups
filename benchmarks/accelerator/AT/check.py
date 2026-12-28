"""Check guide data, exact civil time conversion and complete frame replies."""

from collections import Counter
from datetime import datetime
import re

import workload


def check_size(value):
    text = repr(value)
    assert text.isascii() and len(text) <= 1024 * 1024


def integer(value):
    assert type(value) is int and abs(value) < 2**63


def verify_time(stamp, value, slot):
    # Independent field parsing via fixed-width decimal text.
    fields = f"{stamp:014d}"
    assert len(fields) == 14 and fields.isdecimal()
    parts = [int(fields[i:i + 2]) for i in range(4, 14, 2)]
    moment = datetime(int(fields[:4]), *parts)
    span = moment - datetime(1, 1, 1)
    assert value == span.days * 86400 + span.seconds
    day_minutes = 60 * moment.hour + moment.minute
    weekly_minutes = moment.weekday() * 1440 + day_minutes - 300
    assert slot == (weekly_minutes % 10080) // 5


def direct(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and not initial
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    check_size(payload)
    result = []
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and not changes
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        row = []
        for item in items:
            integer(item)
            value = workload.score(item)
            integer(value)
            slot = workload.post(value)
            integer(slot)
            verify_time(item, value, slot)
            row.append(slot)
        result.append(tuple(row))
    assert 1024 <= total <= 24000
    return tuple(result)


def require(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for index, (reply, wanted) in enumerate(zip(actual, expected)):
        assert type(reply) is tuple and len(reply) == len(wanted)
        for slot in reply:
            integer(slot)
            assert 0 <= slot < 2016
        assert reply == wanted, index
    check_size(actual)


def boundary_case():
    # Monday 05:00 begins a new week. February 29 in 2024 was a Thursday.
    hand = (20240101045959, 20240101050000, 20240101050459, 20240101050500,
            20240102000000, 20240108050000, 20240101050000, 20240229050000)
    frames = [((), hand)]
    for day in range(20240101, 20240108):
        items = []
        for hour in range(24):
            for minute in range(0, 60, 5):
                first = day * 1000000 + hour * 10000 + minute * 100
                items.extend((first, first + 459))
        frames.append(((), tuple(items)))
    frames.append(((), (10101000000, 99991231235959, 20231231235959, 20240101000000,
                        20240229235959, 20240301000000, 20000229000500, 10101050000)))
    return (), tuple(frames)


def inspect_stream(seed, name, frames, answers):
    flat = [item for _, items in frames for item in items]
    assert 3000 <= len(flat) <= 8000
    step = 1 if name == "ordinary" else 2
    if name == "ordinary":
        assert 22 <= len(frames) <= 28 and len(set(flat)) < len(flat)
    else:
        assert 24 <= len(frames) <= 32 and len(frames) % 2 == 0
        assert len(set(flat)) == len(flat)
    changed = same_slot = 0
    for i in range(1, len(frames), step):
        left, right = frames[i - 1][1], frames[i][1]
        assert len(left) == len(right)
        moved = [j for j, (a, b) in enumerate(zip(left, right)) if a != b]
        offsets = {workload.score(right[j]) - workload.score(left[j]) for j in moved}
        assert len(offsets) == 1
        shift = abs(next(iter(offsets)))
        if name == "ordinary":
            assert 24 <= len(moved) <= 78 and shift in (15, 30, 60, 90)
        else:
            assert len(moved) == len(right) == 168 and 30 <= shift <= 180
        changed += len(moved)
        same_slot += sum(answers[i - 1][j] == answers[i][j] for j in moved)
    assert 0 < same_slot < changed
    print(f"seed {seed} {name}, {len(frames)} frames, {len(flat)} items, "
          f"{len(set(flat))} distinct stamps, {len({x // 1000000 for x in flat})} dates, "
          f"{changed} shifted starts, {same_slot} stayed in their slots")


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", label)
    saved = []
    previous = {}
    for seed in (1, 2):
        data = workload.cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert all(type(key) is str for key in data)
        assert data == workload.cases(seed)
        for name, payload in data.items():
            expected = direct(payload)
            actual = workload.special(payload)
            require(actual, expected)
            saved.append((actual, expected))
            if name in previous:
                old_payload, old_answers = previous[name]
                assert payload != old_payload and actual != old_answers
            previous[name] = payload, actual
            frames = payload[1]
            inspect_stream(seed, name, frames, actual)
            cut = len(frames) // 2
            require(workload.special(((), frames[:cut])), expected[:cut])
        assert workload.cases(seed) == data and workload.label() == label

    payload = boundary_case()
    expected = direct(payload)
    assert expected[0] == (2015, 0, 0, 1, 228, 0, 0, 864)
    assert Counter(x for row in expected[1:8] for x in row) == {i: 2 for i in range(2016)}
    require(workload.special(payload), expected)
    reverse = ((), tuple(((), items[::-1]) for _, items in reversed(payload[1])))
    require(workload.special(reverse), tuple(row[::-1] for row in reversed(expected)))
    for actual, expected in saved:
        require(actual, expected)
    print("All checks passed")


if __name__ == "__main__":
    main()
