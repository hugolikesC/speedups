"""Run python3 -B check.py from this directory."""

from random import Random

from workload import cases, special


def read_fields(state, event):
    # Check each table cell against separate location, ticket and loan rules.
    uses, flag = divmod(state, 8)
    open_ticket, location = divmod(flag, 4)
    if event in (0, 1, 2, 3):
        location = event
    if event == 1 and uses < 20:
        uses += 1
    if event in (4, 5):
        uses = 0
    if event in (4, 6):
        open_ticket = 0
    if event in (5, 7):
        open_ticket = 1
    return 8 * uses + 4 * open_ticket + location


def reference(table, histories):
    answers = []
    for state, stream in histories:
        for event in stream:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def verify(label, table, histories, saved):
    expected = reference(table, histories)
    result = special(label, table, histories)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected
    saved.append((result, expected))


def shapes(label, table, histories):
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
    assert all(c.isalpha() or c in " -" for c in label)
    assert type(table) is tuple and len(table) == 8
    for e, row in enumerate(table):
        assert type(row) is bytes and len(row) == 168
        assert all(row[s] == read_fields(s, e) for s in range(168))
        assert len(set(row)) > 1
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for item in histories:
        assert type(item) is tuple and len(item) == 2
        state, events = item
        assert type(state) is int and 0 <= state < 168
        assert type(events) is bytes and len(events) <= 65536
        assert all(e < 8 for e in events)
    sizes = [len(events) for _, events in histories]
    assert 32768 <= sum(sizes) <= 262144
    assert min(sizes) < 12 and max(sizes) >= 1600


def main():
    saved = []
    old = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        label, pair = next(iter(data.items()))
        assert type(pair) is tuple and len(pair) == 2
        table, histories = pair
        shapes(label, table, histories)
        if old is not None:
            assert (label, table) == old[:2] and histories != old[2]
        old = label, table, histories
        verify(label, table, histories, saved)
        verify(label, table, histories[::-1], saved)
        random = Random(seed).random
        arbitrary = tuple((int(random() * 168), bytes(int(random() * 8) for _ in range(n)))
                          for n in range(128))
        verify(label, table, arbitrary, saved)

    verify(label, table, (), saved)
    for s in range(168):
        streams = [b""]
        for e in range(8):
            streams.extend((bytes((e,)), bytes((e,)) * 37))
        verify(label, table, tuple((s, stream) for stream in streams), saved)

    tests = (
        (152, bytes((1, 7, 2, 3, 5))),
        (152, b""),
        (167, bytes((7, 6)) * 40),
        (0, bytes((1, 2)) * 40),
        (95, bytes((5,)) + bytes((0, 1, 2)) * 10 + bytes((4, 7))),
        (163, bytes((4,)) + bytes((7, 6)) * 20 + bytes((5, 1))),
    )
    verify(label, table, tests, saved)
    assert saved[-1][0][:2] == (7, 152)
    assert all(result == expected for result, expected in saved)
    print("Lending history checks passed")


if __name__ == "__main__":
    main()
