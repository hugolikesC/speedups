"""Check the meter table, generator and specialist against chronological replay."""

from itertools import product
from random import Random

from workload import cases, special


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def replay(table, histories):
    result = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        result.append(state)
    return tuple(result)


def verify(label, table, histories):
    expected = replay(table, histories)
    actual = special(label, table, histories)
    require(type(actual) is tuple and all(type(x) is int for x in actual), "result type")
    require(actual == expected, (actual, expected))
    return actual, expected


def validate(table, histories):
    require(type(table) is tuple and len(table) == 101, "action count")
    for watts, transitions in enumerate(table):
        require(type(transitions) is bytes and len(transitions) == 201, "state count")
        for state, successor in enumerate(transitions):
            expected = state - 1 if state > watts * 2 else watts * 2
            require(successor == expected, (watts, state))
    require(type(histories) is tuple and 8 <= len(histories) <= 128, "history count")
    total = 0
    for pair in histories:
        require(type(pair) is tuple and len(pair) == 2, "history shape")
        initial, events = pair
        require(type(initial) is int and 0 <= initial < 201, "initial state")
        require(type(events) is bytes and len(events) <= 65536, "event sequence")
        require(all(e < 101 for e in events), "event code")
        total += len(events)
    require(32768 <= total <= 262144, "event budget")
    return total


def main():
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        require(type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed), "generator")
        ((label, payload),) = jobs.items()
        require(type(label) is str and label.isascii() and label.isprintable()
                and 1 <= len(label) <= 80 and not set("[]|").intersection(label), "label")
        require(type(payload) is tuple and len(payload) == 2, "payload")
        table, histories = payload
        total = validate(table, histories)
        if previous is not None:
            require(previous[:2] == (label, table) and previous[2] != histories, "variation")
        previous = label, table, histories
        saved.append(verify(label, table, histories))
        verify(label, table, histories[::-1])
        print("seed", seed, len(histories), "histories,", total, "events")

    verify(label, table, ())
    verify(label, table, tuple((s, b"") for s in range(201)))
    for e in range(101):
        verify(label, table, tuple((s, bytes((e,))) for s in range(201)))

    edges = ((200, bytes(199)), (200, bytes(200)), (200, bytes(201)),
             (0, bytes((100,)) + bytes(199)), (0, bytes((100,)) + bytes(200)),
             (0, bytes(range(100, -1, -1))), (7, bytes(range(101))),
             (0, bytes((100, 1, 99, 1, 98))), (0, bytes((100, 1, 99, 1, 98))),
             (0, bytes((30, 20, 28))), (44, bytes(65536)))
    verify(label, table, edges)
    for start in (0, 65, 200):
        short = tuple((start, bytes(values))
                      for values in product((0, 1, 50, 99, 100), repeat=4))
        verify(label, table, short)
    for seed in (1, 2):
        rng = Random(seed)
        mixed = tuple((int(rng.random() * 201),
                       bytes(int(rng.random() * 101) for _ in range(n)))
                      for n in (2, 3, 10, 50, 99, 100, 101, 198, 199, 200, 201, 202, 511))
        verify(label, table, mixed)
    require(all(old == expected for old, expected in saved), "saved result changed")
    print("all 20301 single transitions, empty inputs and edge cases passed")


if __name__ == "__main__":
    main()
