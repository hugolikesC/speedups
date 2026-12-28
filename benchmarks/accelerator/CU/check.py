"""Full ranked replies, field limits and pruning counts for conveyor windows."""

from collections import Counter
from itertools import product
import re

import workload as w


def pair(value):
    assert type(value) is tuple and len(value) == 2
    return value


def integer(value):
    assert type(value) is int and abs(value) < 2**63


def word(lane, volume, mass, span):
    return ((volume * 65536 + mass) * 256 + span) * 8 + lane


def validate(payload):
    initial, frames = pair(payload)
    assert len(ascii(payload)) <= 1048576
    bounds = {"cc": 1048575, "g": 32767, "cm": 127}
    required = {side + str(i) + "_" + unit
                for side in ("p", "r") for i in range(8) for unit in bounds}
    assert type(initial) is tuple and 1 <= len(initial) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48

    def fields(pairs):
        assert type(pairs) is tuple
        seen = set()
        for entry in pairs:
            field, value = pair(entry)
            assert type(field) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", field)
            assert field in required and field not in seen
            seen.add(field)
            integer(value)
            assert 0 <= value <= bounds[field[3:]]
        return seen

    assert fields(initial) == required
    integer(w.k())
    total = 0
    for frame in frames:
        changes, items = pair(frame)
        fields(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert 1 <= w.k() <= min(256, len(items))
        total += len(items)
        for item in items:
            integer(item)
            assert 1 <= item // 2**27 <= bounds["cc"]
            assert 1 <= item // 2048 % 65536 <= bounds["g"]
            assert 1 <= item // 8 % 256 <= bounds["cm"]
    assert 1024 <= total <= 24000


def direct(payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    skipped = new_skips = reserve_tests = 0
    seen = set()
    for changes, items in frames:
        state.update(changes)
        scores = []
        top = []
        for item in items:
            raw = w.score(item, state.__getitem__)
            band = w.post(raw)
            integer(raw)
            integer(band)
            scores.append(band)

            # Count shortcuts against the exact prefix, still scoring every row.
            volume = item // 2**27
            floor = top[-1] if len(top) == w.k() else 0
            if (volume + 999) // 1000 <= floor:
                skipped += 1
                new_skips += int(item not in seen)
            elif raw != volume and volume - 1500 > 1000 * floor:
                reserve_tests += 1
            seen.add(item)
            top = sorted(top + [band], reverse=True)[:w.k()]
        order = sorted(range(len(items)), key=lambda i: (-scores[i], i))
        replies.append(tuple(order[:w.k()]))
    return tuple(replies), skipped, new_skips, reserve_tests


def verify(payload):
    expected, skipped, new_skips, reserve_tests = direct(payload)
    answers = w.special(payload)
    assert type(answers) is tuple and len(answers) == len(payload[1])
    assert len(ascii(answers)) <= 1048576
    for j, answer in enumerate(answers):
        assert type(answer) is tuple and len(answer) == len(set(answer)) == w.k()
        for pos in answer:
            integer(pos)
            assert 0 <= pos < len(payload[1][j][1])
        if answer != expected[j]:
            raise AssertionError((j, answer, expected[j]))
    return answers, skipped, new_skips, reserve_tests


def fixture(values):
    return tuple((side + str(i) + "_" + unit, value)
                 for side in ("p", "r") for i in range(8)
                 for unit, value in zip(("cc", "g", "cm"),
                                        values.get(side + str(i), (0, 0, 0))))


def examples():
    initial = fixture({"p0": (8000, 3000, 30), "r0": (12000, 6000, 35),
                       "p1": (20000, 0, 60)})
    items = (word(0, 7950, 2000, 25), word(0, 8100, 2900, 25),
             word(1, 12500, 5000, 30), word(0, 8000, 3000, 30),
             word(1, 12001, 5000, 30), word(0, 11000, 3500, 36),
             word(1, 12500, 5000, 30), word(0, 8000, 3001, 30),
             word(0, 3000, 500, 20), word(1, 7000, 500, 20),
             word(0, 12000, 6000, 35), word(0, 8200, 3100, 27))
    frames = (((("p1_g", 6000),), items), ((("p1_g", 0),), items),
              ((("p0_cc", 0), ("r0_cc", 0)), items))
    assert verify((initial, frames))[0] == (
        (2, 4, 6, 10, 0, 3, 1, 7),
        (10, 0, 3, 1, 7, 11, 8, 2),
        (0, 1, 2, 3, 4, 5, 6, 7))

    # Equality and one-unit failures in each measurement, including the top bit.
    empty = word(0, 1, 1, 1)
    for side in ("p7", "r7"):
        for volume, mass, span in ((1500, 1, 1), (1501, 12, 7), (1048575, 32767, 127)):
            package = word(7, volume, mass, span)
            changes = []
            for dv, dm, ds in product((0, 1), repeat=3):
                patch = ((side + "_cc", volume - dv), (side + "_g", mass - dm),
                         (side + "_cm", span - ds))
                changes.append((patch, (empty,) * 7 + (package,)))
            result = verify((fixture({}), tuple(changes)))[0]
            assert (result[0][0] == 7) == (side == "p7" or volume > 1500)
            assert all(reply == tuple(range(8)) for reply in result[1:])


if __name__ == "__main__":
    assert type(w.label()) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", w.label())
    examples()
    first = None
    saved = []
    print("seed case frames items distinct singletons skipped first-occurrence-skips primary-tests reserve-tests")
    for seed in (1, 2):
        cases = w.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        again = w.cases(seed)
        assert cases == again
        for name, payload in cases.items():
            validate(payload)
            if first is not None:
                assert payload != first[name]
            answers, skipped, new_skips, reserves = verify(payload)
            assert payload == again[name]
            saved.append((answers, direct(payload)[0]))
            frames = payload[1]
            frequency = Counter(item for _, items in frames for item in items)
            n = sum(frequency.values())
            print(seed, name, len(frames), n, len(frequency),
                  sum(v == 1 for v in frequency.values()), skipped, new_skips, n - skipped, reserves)
        first = cases
    assert all(a == b for a, b in saved)
    print("OK")
