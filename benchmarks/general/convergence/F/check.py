"""Verify the rental rules, generated histories and manual implementation."""

from itertools import product

import workload


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def desk_rule(event, state):
    """Interpret one message as assignments to four separate fields."""
    out, booked, due, missing = (bool(state & b) for b in (1, 2, 4, 8))
    if event == 0:
        booked = True
    elif event == 1:
        booked = False
    elif event == 2:
        out, booked = True, False
    elif event == 3:
        out, due = False, True
    elif event == 4:
        due, missing = False, False
    elif event == 5:
        due, missing = False, True
    elif event == 6:
        missing = False
    elif event == 7:
        out = booked = due = missing = False
    else:
        raise AssertionError("invalid code")
    return int(out) + 2 * booked + 4 * due + 8 * missing


def reference(table, histories):
    answers = []
    for state, events in histories:
        for code in events:
            state = table[code][state]
        answers.append(state)
    return tuple(answers)


def check_answers(label, table, histories):
    want = reference(table, histories)
    got = workload.special(label, table, histories)
    require(type(got) is tuple and all(type(x) is int for x in got), "answer types")
    require(got == want, "answer values or order")
    return got


def generated():
    saved = []
    for seed in (1, 2):
        jobs = workload.cases(seed)
        require(type(jobs) is dict and len(jobs) == 1, "one case")
        label, payload = next(iter(jobs.items()))
        require(type(label) is str and 1 <= len(label) <= 80 and label.isascii()
                and all(c.isalpha() or c in " -" for c in label), "label")
        require(type(payload) is tuple and len(payload) == 2, "payload")
        table, histories = payload
        require(type(table) is tuple and len(table) == 8, "event count")
        for code, row in enumerate(table):
            require(type(row) is bytes and len(row) == 16 and max(row) < 16, "row")
            for state, next_state in enumerate(row):
                require(next_state == desk_rule(code, state), (code, state))
                require(next_state == row[0] | (state & (row[0] ^ row[-1])), "field rule")
        require([i for i, row in enumerate(table) if len(set(row)) == 1] == [7], "reset")
        require(type(histories) is tuple and 8 <= len(histories) <= 128, "histories")
        total = resets = 0
        for entry in histories:
            require(type(entry) is tuple and len(entry) == 2, "history")
            initial, events = entry
            require(type(initial) is int and 0 <= initial < 16, "initial state")
            require(type(events) is bytes and 280 <= len(events) <= 400 and max(events) < 8,
                    "events")
            total += len(events)
            resets += events.count(7)
        require(32_768 <= total <= 262_144, "event budget")
        got = check_answers(label, table, histories)
        saved.append((label, table, histories, got))
        require(workload.cases(seed) == jobs, "repeatability")
        print(seed, len(histories), "histories", total, "events", resets, "stocktakes")
    require(saved[0][:2] == saved[1][:2] and saved[0][2] != saved[1][2], "seed contract")
    return saved


def main():
    saved = generated()
    label, table = saved[0][:2]
    check_answers(label, table, ())
    n = 0
    for length in range(5):
        words = tuple(map(bytes, product(range(8), repeat=length)))
        for initial in range(16):
            histories = tuple((initial, word) for word in words)
            check_answers(label, table, histories)
            n += len(histories)
    check_answers(label, table, (
        (15, b"\x00" * 65_536), (11, b"\x07" + b"\x01" * 65_535),
        (15, b"\x02\x05" * 200 + b"\x07"), (3, b"\x07\x07\x05\x00"),
        (9, b""), (9, b"\x00"), (9, b""),
    ))
    for label, table, histories, earlier in reversed(saved):
        require(earlier == reference(table, histories), "saved answers")
        require(check_answers(label, table, histories[::-1]) == earlier[::-1], "reordering")
    print(n, "short histories plus boundary checks passed")


if __name__ == "__main__":
    main()
