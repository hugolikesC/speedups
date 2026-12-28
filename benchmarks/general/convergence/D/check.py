"""Run python3 -B check.py beside workload.py with assertions enabled."""

from itertools import product

from workload import cases, special


def replay(table, histories):
    results = []
    for state, log in histories:
        for event in log:
            state = table[event][state]
        results.append(state)
    return tuple(results)


def rule(initial, event):
    blanks, route = divmod(initial, 4)
    if event == 0:
        blanks = max(0, blanks - 1)
    elif event == 1:
        blanks = 50
    elif event == 2:
        blanks, route = 50, 0
    else:
        route = event - 3
    return 4 * blanks + route


def verify(label, table, histories):
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == replay(table, histories)
    return actual


def generated(seed):
    jobs = cases(seed)
    assert type(jobs) is dict and len(jobs) == 1
    label, job = next(iter(jobs.items()))
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
    assert all(c.isalpha() or c in " -" for c in label)
    assert type(job) is tuple and len(job) == 2
    table, histories = job
    assert type(table) is tuple and len(table) == 7
    for event, row in enumerate(table):
        assert type(row) is bytes and len(row) == 204 and max(row) < 204
        assert all(next_state == rule(i, event) for i, next_state in enumerate(row))
    assert [i for i, row in enumerate(table) if len(set(row)) == 1] == [2]
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        initial, log = pair
        assert type(initial) is int and 0 <= initial < 204
        assert type(log) is bytes and len(log) <= 65_536
        assert all(event < 7 for event in log)
    assert 32_768 <= sum(len(log) for _, log in histories) <= 262_144
    assert jobs == cases(seed)
    return label, table, histories


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    label, table, batch = generated(1)
    saved = verify(label, table, batch)
    other_label, other_table, other_batch = generated(2)
    assert (label, table) == (other_label, other_table)
    assert batch != other_batch
    verify(other_label, other_table, other_batch)
    assert verify(label, table, batch[::-1]) == saved[::-1]
    assert verify(label, table, ()) == ()

    # Every starting state and every event sequence through length three.
    words = tuple(bytes(w) for length in range(4)
                  for w in product(range(7), repeat=length))
    for initial in range(204):
        verify(label, table, tuple((initial, w) for w in words))

    example = bytes([0, 6, 1, 0])
    edges = ((13, example), (13, example + bytes([2, 5, 0, 0])),
             (2, bytes([0, 0, 6, 0])), (203, bytes([2, 2])),
             (3, bytes([2, 0, 6, 1, 0, 0])), (203, bytes(65_536)))
    assert verify(label, table, edges) == (199, 194, 3, 200, 195, 3)
    assert saved == replay(table, batch)
    print("OK, both seeds and all inputs up to three events agree with replay.")


if __name__ == "__main__":
    main()
