"""Compare the full table walk, a remaining-space model and the specialist."""

from itertools import product

from workload import cases, special


def layout_by_free_space(initial, events):
    free = 60 - initial
    for code in events:
        if code == 12:
            free = 60
        else:
            height = code + 1
            if free < height:
                free = 60
            free -= height
    return 60 - free


def walk(table, state, events):
    for code in events:
        state = table[code][state]
    return state


def check(label, table, histories):
    expected = tuple(layout_by_free_space(s, e) for s, e in histories)
    assert tuple(walk(table, s, e) for s, e in histories) == expected
    answers = special(label, table, histories)
    assert type(answers) is tuple and all(type(x) is int for x in answers)
    assert answers == expected
    return answers, expected


def generated(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1 and data == cases(seed)
    (label, payload), = data.items()
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 80
    assert all(c.isalpha() or c in " -" for c in label)
    assert type(payload) is tuple and len(payload) == 2
    table, histories = payload
    assert type(table) is tuple and len(table) == 13
    assert all(type(row) is bytes and len(row) == 61 and max(row) < 61
               for row in table)
    assert [i for i, row in enumerate(table) if len(set(row)) == 1] == [12]
    assert type(histories) is tuple and len(histories) == 128
    for pair in histories:
        assert type(pair) is tuple and len(pair) == 2
        initial, events = pair
        assert type(initial) is int and 0 <= initial <= 60
        assert type(events) is bytes and 256 <= len(events) <= 448
        assert max(events) < len(table)
    assert 32768 <= sum(len(e) for _, e in histories) <= 262144
    return label, table, histories


def main():
    label, table, first = generated(1)
    saved = [check(label, table, first)]
    label2, table2, second = generated(2)
    assert (label, table) == (label2, table2) and first != second
    saved.append(check(label2, table2, second))

    check(label, table, ())
    # Every starting occupancy and every string of zero, one or two tokens.
    for length in (0, 1, 2):
        for codes in product(range(13), repeat=length):
            events = bytes(codes)
            check(label, table, tuple((used, events) for used in range(61)))

    examples = ((57, bytes([2])), (57, bytes([2, 0])), (60, b""),
                (19, bytes([11, 12, 12])), (38, bytes([12, 11, 11, 2])))
    assert check(label, table, examples)[0] == (60, 1, 60, 0, 27)
    assert all(answers == expected for answers, expected in saved)
    print("PASS both seeds, empty batch, all short transitions and saved results")


if __name__ == "__main__":
    main()
