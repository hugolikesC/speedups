"""Compare the closing balances with chronological replay and a two-ledger model."""

from collections import deque
from itertools import product

from workload import cases, special


def replay(table, state, events):
    for e in events:
        state = table[e][state]
    return state


def ledger(initial, events):
    stock, owed = max(0, initial - 6), max(0, 6 - initial)
    for code in events:
        if code < 3:
            requested = code + 1
            filled = min(stock, requested)
            stock -= filled
            owed = min(6, owed + requested - filled)
        else:
            received = 12 if code == 3 else 24
            allocated = min(received, owed)
            owed -= allocated
            stock = min(24, stock + received - allocated)
    return 6 + stock - owed


def verify(label, table, histories):
    expected = tuple(replay(table, s, seq) for s, seq in histories)
    assert expected == tuple(ledger(s, seq) for s, seq in histories)
    actual = special(label, table, histories)
    assert type(actual) is tuple and all(type(s) is int for s in actual)
    assert actual == expected
    return actual, expected


def suffix_length(table, initial, events, expected):
    # Compose actual table rows until all 31 possible incoming states agree.
    image = bytes(range(31))
    used = 0
    for code in reversed(events):
        image = bytes(image[s] for s in table[code])
        used += 1
        if image.count(image[0]) == 31:
            break
    assert image[initial] == expected
    return used


def check_maps(label, table):
    """Test one shortest word for each reachable function on the 31 states."""
    identity = bytes(range(31))
    pending = deque([(identity, b"")])
    seen = {identity}
    while pending:
        image, word = pending.popleft()
        actual = special(label, table, tuple((s, word) for s in range(31)))
        assert type(actual) is tuple and all(type(s) is int for s in actual)
        assert actual == tuple(image)
        for code, row in enumerate(table):
            # Prepend the event to this word by composing their state maps.
            new = bytes(image[s] for s in row)
            if new not in seen:
                seen.add(new)
                pending.append((new, bytes((code,)) + word))
    print("Distinct reachable state maps checked", len(seen))


def generated(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1 and data == cases(seed)
    ((label, payload),) = data.items()
    assert type(label) is str and 1 <= len(label) <= 80 and label.isascii()
    assert all(c.isalpha() or c in " -" for c in label)
    assert type(payload) is tuple and len(payload) == 2
    table, histories = payload
    assert type(table) is tuple and len(table) == 5
    for row in table:
        assert type(row) is bytes and len(row) == 31 and min(row) < max(row) < 31
    assert type(histories) is tuple and 8 <= len(histories) <= 128
    for item in histories:
        assert type(item) is tuple and len(item) == 2
        s, seq = item
        assert type(s) is int and 0 <= s < 31
        assert type(seq) is bytes and len(seq) <= 65536 and max(seq, default=0) < 5
    total = sum(len(seq) for _, seq in histories)
    assert 32768 <= total <= 262144
    actual, expected = verify(label, table, histories)
    used = sum(suffix_length(table, s, seq, ans)
               for (s, seq), ans in zip(histories, expected))
    print("seed", seed, "histories", len(histories), "events", total, "suffix events", used)
    return label, table, histories, actual, expected


def main():
    first, second = generated(1), generated(2)
    label, table = first[:2]
    assert first[:2] == second[:2] and first[2] != second[2]
    verify(label, table, ())
    check_maps(label, table)
    # Includes empty histories and every single transition from every state.
    for size in range(5):
        for word in product(range(5), repeat=size):
            seq = bytes(word)
            verify(label, table, tuple((s, seq) for s in range(31)))

    # A range one unit short of collapse, exact crossings and overshoots.
    for seq in (b"\x02" * 9 + b"\x01", b"\x02" * 10, b"\x02" * 11 + b"\x03",
                bytes((3, 2, 2, 4)), bytes((3, 4, 1))):
        verify(label, table, tuple((s, seq) for s in range(30, -1, -1)))

    # Balanced restocking can preserve the initial balance for a full history.
    long_word = bytes((3, 2, 2, 2, 2)) * 13107 + b"\x00"
    assert len(long_word) == 65536
    mixed = ((30, long_word), (7, bytes((2, 3, 0))), (4, b""), (0, long_word), (4, b""))
    assert verify(label, table, mixed)[0] == (17, 15, 4, 0, 4)
    for _, _, histories, saved, expected in (second, first):
        reverse, _ = verify(label, table, histories[::-1])
        assert reverse == expected[::-1] and saved == expected
    print("Passed generated, exhaustive short, boundary and saved-answer checks.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    main()
