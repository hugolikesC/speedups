"""Independent typesetting rules and chronological replay checks."""

from itertools import product

from workload import cases, special


def next_position(state, event):
    column, line = divmod(state, 56)
    if event == 0:
        return (column + (line != 0)) % 4 * 56
    if event == 4:
        if state == 0 or state > 112:
            return 0
        return 112
    if event == 5:
        return 0
    if event == 6:
        if line == 55:
            column, line = column + 1, 0
        line += 2
    else:
        line += event
    return (column * 56 + line) % 224


def reference(table, histories):
    answers = []
    for initial, events in histories:
        position = initial
        for event in events:
            position = table[event][position]
        answers.append(position)
    return tuple(answers)


def compare(label, table, histories):
    expected = reference(table, histories)
    result = special(label, table, histories)
    assert type(result) is tuple and all(type(x) is int for x in result)
    assert result == expected
    return result, expected


def main():
    saved = []
    tables = []
    previous = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        (label, payload), = data.items()
        assert type(label) is str and label == "two-column-catalog-pagination"
        assert type(payload) is tuple and len(payload) == 2
        table, histories = payload
        assert type(table) is tuple and len(table) == 7
        for event, transition in enumerate(table):
            assert type(transition) is bytes and len(transition) == 224
            assert all(transition[s] == next_position(s, event) for s in range(224))
        tables.append(table)
        assert type(histories) is tuple and 8 <= len(histories) <= 128
        assert histories != previous
        previous = histories
        total = 0
        for pair in histories:
            assert type(pair) is tuple and len(pair) == 2
            initial, events = pair
            assert type(initial) is int and 0 <= initial < 224
            assert type(events) is bytes and len(events) <= 65536
            assert all(c < 7 for c in events)
            total += len(events)
        assert 32768 <= total <= 262144
        saved.append(compare(label, table, histories))
        print(seed, len(histories), "histories", total, "event bytes")
    assert tables[0] == tables[1]

    transitions = tuple((s, bytes((e,))) for s in range(224) for e in range(7))
    triples = tuple((s, bytes(seq)) for seq in product(range(7), repeat=3)
                    for s in (0, 54, 55, 56, 111, 112, 167, 223))
    edges = ((53, bytes((2, 6, 1, 4, 3))), (93, b""), (223, bytes((6,))),
             (11, b"\x01" * 65536), (111, b"\x05" * 8),
             (87, bytes((0, 4, 6)) * 100),
             (52, bytes((5, 5, 6)) + b"\x02" * 75 + bytes((4, 0))),
             (0, b"\x01" * 7 + b"\x06"), (0, b"\x01" * 8 + b"\x06"))
    assert reference(table, edges)[:3] == (115, 93, 2)
    for batch in ((), tuple((s, b"") for s in range(224)), transitions, triples,
                  edges, edges[::-1] + edges, ()):
        saved.append(compare(label, table, batch))
    assert all(answer == expected for answer, expected in saved)
    print("All transition, replay and saved-answer checks passed.")


if __name__ == "__main__":
    main()
