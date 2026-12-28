"""Check all station outcomes against chronological table replay."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    answers = []
    for initial, events in histories:
        state = initial
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def verify(label, table, histories):
    expected = replay(table, histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and len(actual) == len(histories)
    assert all(type(x) is int and 0 <= x <= 24 for x in actual)
    assert actual == expected, (actual, expected)
    return actual


def generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
    label, = jobs
    assert type(label) is str and 1 <= len(label) <= 80
    assert label.isascii() and all(c.isalpha() or c in " -" for c in label)
    assert type(jobs[label]) is tuple
    table, histories = jobs[label]
    assert type(table) is tuple and len(table) == 6
    for row, move in zip(table, (-1, 1, -2, 2, -4, 4)):
        assert type(row) is bytes and len(row) == 25 and max(row) < 25
        assert len(set(row)) > 1
        for bikes in range(25):
            accepted = min(bikes, -move) if move < 0 else min(24 - bikes, move)
            assert row[bikes] == (bikes - accepted if move < 0 else bikes + accepted)
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = 0
    for h in histories:
        assert type(h) is tuple and len(h) == 2
        opening, events = h
        assert type(opening) is int and 0 <= opening < 25
        assert type(events) is bytes and len(events) <= 65536
        assert all(e < 6 for e in events)
        total += len(events)
    assert 32768 <= total <= 262144
    answers = verify(label, table, histories)
    assert verify(label, table, histories[::-1]) == answers[::-1]
    assert answers == replay(table, histories)
    print("Seed", seed, "passed", len(histories), "stations and", total, "events")
    return label, table, histories, answers


def edges(label, table):
    assert verify(label, table, ()) == ()
    states = tuple(range(24, -1, -1))
    empty = verify(label, table, tuple((x, b"") for x in states))
    assert empty == states

    # Enumerate every single move and all histories through four moves.
    tested = 0
    for length in range(1, 5):
        for codes in product(range(6), repeat=length):
            data = bytes(codes)
            verify(label, table, tuple((x, data) for x in states))
            tested += len(states)

    # The final stock can be strictly between zero and 24 even when all
    # openings give the same answer. Exercise exact and overshooting bounds.
    for k in range(25):
        for van, unit, later, final in ((5, 1, 0, 24 - k), (4, 0, 1, k)):
            for extra in range(4):
                data = bytes([van]) * 6 + bytes([unit]) * extra + bytes([later]) * k
                assert verify(label, table, tuple((x, data) for x in states)) == (final,) * 25
                tested += len(states)
    # A long balanced history retains distinct results for different starts.
    loop = bytes((0, 1)) * 32768
    assert verify(label, table, ((0, loop), (7, loop), (24, loop))) == (1, 7, 24)
    # Identical net moves in a different order can produce different endpoints.
    assert verify(label, table, ((0, bytes((0, 1))), (0, bytes((1, 0))))) == (1, 0)
    assert empty == states
    print(tested, "finite move sequences with opening states passed, plus empty and long cases")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Checks require assertions")
    name, table, histories, saved = generated(1)
    other_name, other_table, other_histories, other_answers = generated(2)
    assert (name, table) == (other_name, other_table)
    assert histories != other_histories and saved != other_answers
    edges(name, table)
    assert saved == replay(table, histories)
    assert other_answers == replay(other_table, other_histories)
