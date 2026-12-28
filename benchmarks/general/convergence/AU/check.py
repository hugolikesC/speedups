"""Check chronological replay, the indicator encoding and the specialist."""

from workload import cases, special


def _require(ok):
    if not ok:
        raise AssertionError("equipment history check failed")


def _replay(table, initial, events):
    state = initial
    for event in events:
        state = table[event][state]
    return state


def _panel(initial, events):
    modes = [initial // (4 ** i) % 4 for i in range(4)]
    for event in events:
        station, mode = divmod(event, 4)
        modes[station] = mode
    return sum(mode * 4 ** i for i, mode in enumerate(modes))


def _verify(actual, expected):
    _require(type(actual) is tuple and actual == expected)
    _require(all(type(state) is int for state in actual))


def _check(label, table, histories):
    expected = tuple(_replay(table, s, e) for s, e in histories)
    _require(expected == tuple(_panel(s, e) for s, e in histories))
    actual = special(label, table, histories)
    _verify(actual, expected)
    return actual, expected


def check():
    saved = []
    prior = None
    for seed in (1, 2):
        job = cases(seed)
        _require(type(job) is dict and len(job) == 1 and job == cases(seed))
        (label, payload), = job.items()
        _require(type(label) is str and 1 <= len(label) <= 80 and label.isascii())
        _require(all(c.isalpha() or c in " -" for c in label))
        _require(type(payload) is tuple and len(payload) == 2)
        table, histories = payload
        _require(type(table) is tuple and len(table) == 16)
        _require(all(type(row) is bytes and len(row) == 256 and len(set(row)) == 64
                     for row in table))
        _require(type(histories) is tuple and 8 <= len(histories) <= 128)
        for pair in histories:
            _require(type(pair) is tuple and len(pair) == 2)
            s, events = pair
            _require(type(s) is int and 0 <= s < 256)
            _require(type(events) is bytes and len(events) <= 65536 and max(events, default=0) < 16)
        total = sum(len(e) for _, e in histories)
        _require(32768 <= total <= 262144)
        if prior is not None:
            _require((label, table) == prior[:2] and histories != prior[2])
        prior = label, table, histories
        saved.append(_check(label, table, histories))
        print(seed, len(histories), "histories,", total, "events")

    saved.append(_check(label, table, ()))
    saved.append(_check(label, table, tuple((s, b"") for s in range(256))))
    singles = tuple((s, bytes((e,))) for s in range(256) for e in range(16))
    saved.append(_check(label, table, singles))
    pairs = tuple((171, bytes((a, b))) for a in range(16) for b in range(16))
    saved.append(_check(label, table, pairs))
    probes = ((85, bytes((2, 11, 1, 12))), (255, bytes(range(16)) * 8),
              (0, bytes((8, 9, 11, 10)) * 1024), (99, bytes((15,)) * 500),
              (85, b""), (42, bytes((0, 5, 10, 15))), (85, bytes((2, 11, 1, 12))))
    saved.append(_check(label, table, probes))
    _require(saved[-1][0][0] == 53)
    for actual, expected in saved:
        _verify(actual, expected)
    print("ok", sum(len(expected) for _, expected in saved), "final states")


if __name__ == "__main__":
    check()
