"""Check the event table, generated logs and arbitrary mode changes."""

from random import Random

from workload import cases, special


def step(state, event):
    if event == 128:
        return state | 128
    if event == 129:
        return state & 127
    if state >= 128:
        return state
    return (state + event) // 2


def replay(table, initial, log):
    state = initial
    for event in log:
        state = table[event][state]
    return state


def compare(label, table, histories):
    expected = tuple(replay(table, start, log) for start, log in histories)
    result = special(label, table, histories)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected
    return result, expected


def generated(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1 and data == cases(seed)
    label, = data
    assert type(label) is str and 1 <= len(label) <= 80
    assert label.isascii() and label.isprintable() and not set("[]|").intersection(label)
    payload = data[label]
    assert type(payload) is tuple
    table, histories = payload
    assert type(table) is tuple and len(table) == 130
    assert all(type(row) is bytes and len(row) == 256 for row in table)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for pair in histories:
        assert type(pair) is tuple
        s, log = pair
        assert type(s) is int and 0 <= s < 256
        assert type(log) is bytes and len(log) <= 65536
        assert all(event < len(table) for event in log)
    assert 32768 <= sum(len(log) for _, log in histories) <= 262144
    return label, table, histories


def main():
    label, table, first = generated(1)
    name, again, second = generated(2)
    assert name == label and again == table and first != second
    saved = [compare(label, table, first), compare(label, table, second)]
    compare(label, table, ())
    for event, row in enumerate(table):
        assert tuple(row) == tuple(step(s, event) for s in range(256))
        assert len(set(row)) > 1
        compare(label, table, tuple((s, bytes((event,))) for s in range(256)))

    logs = (
        (), (0,) * 6, (127,) * 7, (64,) * 128,
        (128, 0, 128, 127, 129, 129), (128, 129) * 16,
        (1, 2, 3, 4, 5, 6, 7, 128, 0, 128),
        (128, 9, 129) + (33,) * 24 + (128, 0),
        (127, 9, 12, 128, 129, 3, 4, 2, 129, 0, 0),
        (0, 127) * 15 + (128, 0, 127, 129) + (127, 0) * 16,
    )
    for events in logs:
        log = bytes(events)
        compare(label, table, tuple((s, log) for s in range(256)))

    for seed in (1, 2):
        draw = Random(seed).random
        mixed = tuple((int(256 * draw()), bytes(int(130 * draw()) for _ in range(i)))
                      for i in range(128))
        compare(label, table, mixed + mixed[::-1])
    assert all(result == expected for result, expected in saved)
    print("OK")


if __name__ == "__main__":
    main()
