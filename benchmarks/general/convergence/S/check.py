"""Independent replay, queue semantics, saturation and batch boundary checks."""

from collections import deque
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path


spec = spec_from_file_location("dispatch_history", Path(__file__).with_name("workload.py"))
workload = module_from_spec(spec)
spec.loader.exec_module(workload)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def replay(table, histories):
    answers = []
    for initial, events in histories:
        current = initial
        for code in events:
            current = table[code][current]
        answers.append(current)
    return tuple(answers)


def compare(label, table, histories):
    expected = replay(table, histories)
    actual = workload.special(label, table, histories)
    require(type(actual) is tuple and all(type(x) is int for x in actual), "answer types")
    require(actual == expected, "ordered answers")
    return actual, expected


def check_table(label, table):
    require(type(table) is tuple and len(table) == 4, "event count")
    # Independent interpretation using a tray of tokens.
    for event, transition in enumerate(table):
        require(type(transition) is bytes and len(transition) == 17, "state count")
        require(max(transition) < 17 and len(set(transition)) > 1, "range or reset")
        for initial in range(17):
            tray = [1] * initial
            if event in (0, 2):
                tray.extend([1] if event == 0 else [1, 1])
                del tray[16:]
            elif event == 1:
                del tray[:1]
            else:
                del tray[:3]
            require(transition[initial] == len(tray), "transition rule")
    compare(label, table, ())
    compare(label, table, tuple((i, b"") for i in range(17)))
    compare(label, table, tuple((i, bytes([e])) for e in range(4) for i in range(17)))


def edges(label, table):
    # Distinct entry states matter for a balanced tail. Overshooting either
    # boundary before a reversal can also leave a strictly interior answer.
    balanced = bytes((0, 1)) * 128
    logs = (
        bytes([2]) * 24 + bytes([3]) * 2,
        bytes([3]) * 24 + bytes([2]) * 3,
        bytes([2]) * 8 + balanced,
        bytes([3]) * 6 + balanced,
        bytes((2, 3, 0)) * 113,
    )
    histories = tuple((i, log) for log in logs for i in range(17))
    answers, _ = compare(label, table, histories)
    require(answers[:68] == (10,) * 17 + (6,) * 17 + (15,) * 17 + (0,) * 17, "overshoot")
    for n in (15, 16, 17, 255, 256, 257, 511):
        paths = tuple((i, (pattern * n)[:n]) for i in range(17)
                      for pattern in (b"\0\1", b"\1\0", b"\2", b"\3", b"\2\3\0"))
        compare(label, table, paths)
    compare(label, table, ((7, bytes((0, 1)) * 32768),))
    for pattern in product(range(4), repeat=4):
        compare(label, table, tuple((i, bytes(pattern) * 5) for i in range(17)))


def reachable_maps(label, table):
    """Compare one witness for each distinct map from entry to exit counts."""
    identity = bytes(range(17))
    seen = {identity}
    pending = deque([(identity, b"")])
    # A neutral prefix keeps every witness on the backward path.
    starts = tuple((s, (b"\0\1" if s < 16 else b"\1\0") * 9) for s in identity)
    while pending:
        mapping, events = pending.popleft()
        histories = tuple((s, prefix + events) for s, prefix in starts)
        got = workload.special(label, table, histories)
        require(got == tuple(mapping), "reachable state map")
        for code, next_state in enumerate(table):
            extended = bytes(next_state[x] for x in mapping)
            if extended not in seen:
                seen.add(extended)
                pending.append((extended, events + bytes([code])))
    return len(seen)


def main():
    previous = None
    saved = []
    for seed in (1, 2):
        sample = workload.cases(seed)
        require(type(sample) is dict and len(sample) == 1, "case count")
        label, pair = next(iter(sample.items()))
        require(type(label) is str and label.isascii() and 1 <= len(label) <= 80
                and all(ch.isalpha() or ch in " -" for ch in label), "case label")
        require(type(pair) is tuple and len(pair) == 2, "case shape")
        table, histories = pair
        require(type(histories) is tuple and 8 <= len(histories) <= 128, "batch type or size")
        size = 0
        for entry in histories:
            require(type(entry) is tuple and len(entry) == 2, "history")
            state, events = entry
            require(type(state) is int and 0 <= state < 17, "initial state")
            require(type(events) is bytes and len(events) <= 65536 and max(events, default=0) < 4,
                    "event encoding")
            size += len(events)
        require(32768 <= size <= 262144, "event budget")
        if previous is None:
            check_table(label, table)
            edges(label, table)
            print(reachable_maps(label, table), "distinct state maps represented")
        else:
            require(previous[:2] == (label, table) and previous[2] != histories, "seed contract")
        previous = label, table, histories
        saved.append(compare(label, table, histories))
        compare(label, table, histories[::-1] + histories[:1])
        require(sample == workload.cases(seed), "local generation")
        print("seed", seed, len(histories), "histories,", size, "events")
    require(all(answer == expected for answer, expected in saved), "saved answer changed")
    print("All replay, transition, order, saturation and type checks passed.")


if __name__ == "__main__":
    main()
