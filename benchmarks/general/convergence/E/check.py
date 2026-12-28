"""Compare the restore operation with replay and independent rally counts."""

from itertools import product

from workload import cases, special


def count_rallies(initial, events):
    # Retain unbounded point counts during play. Compress only the final score.
    server, score = divmod(initial, 18)
    if score < 16:
        points = list(divmod(score, 4))
    else:
        points = [3, 3]
        points[score - 16] += 1

    for event in events:
        if event >= 2:
            server = event - 2
            points = [0, 0]
        else:
            points[event] += 1
            if points[event] >= 4 and points[event] - points[1 - event] >= 2:
                server = 1 - server
                points = [0, 0]

    a, b = points
    if min(a, b) < 3:
        score = 4 * a + b
    elif a == b:
        score = 15
    else:
        score = 16 if a > b else 17
    return 18 * server + score


def replay(table, state, events):
    for event in events:
        state = table[event][state]
    return state


def verify(label, table, histories):
    expected = tuple(count_rallies(s, e) for s, e in histories)
    assert tuple(replay(table, s, e) for s, e in histories) == expected
    result = special(label, table, histories)
    assert type(result) is tuple and len(result) == len(histories)
    assert all(type(x) is int for x in result)
    assert result == expected, (result, expected)
    return result, expected


def generated(seed):
    batch = cases(seed)
    assert type(batch) is dict and len(batch) == 1
    assert batch == cases(seed)
    label, pair = next(iter(batch.items()))
    assert type(label) is str and 1 <= len(label) <= 80
    assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
    assert type(pair) is tuple and len(pair) == 2
    table, histories = pair
    assert type(table) is tuple and len(table) == 4
    for mapping in table:
        assert type(mapping) is bytes and len(mapping) == 36 and max(mapping) < 36
    assert table[2] == bytes(36) and table[3] == bytes([18]) * 36
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for history in histories:
        assert type(history) is tuple and len(history) == 2
        state, events = history
        assert type(state) is int and 0 <= state < 36
        assert type(events) is bytes and len(events) <= 65536
        assert all(x < 4 for x in events)
    assert 32768 <= sum(len(e) for _, e in histories) <= 262144
    return label, table, histories


def main():
    if not __debug__:
        raise RuntimeError("enable assertions to run these checks")
    label, table, first = generated(1)
    name, other, second = generated(2)
    assert (label, table) == (name, other) and first != second
    saved = [verify(label, table, batch) for batch in (first, second, ())]

    # Every starting state and all button strings of length zero through four.
    tested = 0
    for length in range(5):
        for word in product(range(4), repeat=length):
            events = bytes(word)
            group = tuple((state, events) for state in range(36))
            verify(label, table, group)
            tested += len(group)

    examples = (
        (0, bytes((1, 1, 3, 0, 1, 0))),
        (0, bytes((0, 1)) * 3 + bytes((0, 1, 1, 1))),
        (15, bytes((0, 1)) * 32768),
        (35, bytes((3, 3, 2))),
        (34, b""),
    )
    saved.append(verify(label, table, examples))
    assert saved[-1][0] == (27, 18, 15, 0, 34)
    verify(label, table, examples[::-1] + examples[:2])

    # Vary restart order, word alignment and the scalar tail independently.
    aligned = tuple((27, bytes(pad) + bytes((5 - restart, restart)) +
                     bytes((0, 1, 1, 0, 1, 1, 0, 1)) + bytes(tail))
                    for restart in (2, 3) for pad in range(4) for tail in range(4))
    verify(label, table, aligned)
    for result, expected in saved:
        assert result == expected
    print("OK", len(first) + len(second), "generated histories,", tested,
          "short histories, boundary checks and saved results")


if __name__ == "__main__":
    main()
