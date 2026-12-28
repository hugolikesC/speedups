"""Compare complete outputs with chronological replay and inventory arithmetic."""

from random import Random

from workload import cases, special


def reference(table, histories):
    answers = []
    for state, events in histories:
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)


def verify(name, table, histories):
    expected = reference(table, histories)
    actual = special(name, table, histories)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected
    return actual, expected


def validate(seed):
    data = cases(seed)
    assert type(data) is dict and len(data) == 1
    name, = data
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 80
    assert all(ch.isalpha() or ch in ' -' for ch in name)
    assert type(data[name]) is tuple
    table, histories = data[name]
    assert type(table) is tuple and len(table) == 8
    for event, transitions in enumerate(table):
        assert type(transitions) is bytes and len(transitions) == 193
        assert len(set(transitions)) > 1
        for state, result in enumerate(transitions):
            units = (1, 2, 6, 12)[event % 4]
            net = state - 48
            net = min(144, net + units) if event >= 4 else max(-48, net - units)
            assert result == net + 48

    assert type(histories) is tuple and 8 <= len(histories) <= 128
    total = 0
    for item in histories:
        assert type(item) is tuple
        state, events = item
        assert type(state) is int and 0 <= state <= 192
        assert type(events) is bytes and len(events) <= 65536
        assert all(x < 8 for x in events)
        total += len(events)
    assert 32768 <= total <= 262144
    print('seed', seed, 'histories', len(histories), 'events', total)
    return name, table, histories


def boundaries(name, table):
    verify(name, table, ())
    for state in range(193):
        verify(name, table, ((state, b''),) + tuple((state, bytes((e,))) for e in range(8)))
    for e in range(8):
        count = 192 // (1, 2, 6, 12)[e % 4]
        for n in (7, 8, 9, count - 1, count, count + 1, 383, 384, 385, 392):
            events = bytes((e,)) * n
            tail = bytes((e,)) * n + bytes((e ^ 4,)) * 3
            verify(name, table, tuple((s, seq) for s in (0, 1, 48, 191, 192)
                                      for seq in (events, tail, tail[::-1])))
    alternating = bytes((0, 4)) * 32768
    large = ((0, alternating), (192, alternating), (35, bytes([7]) * 65536),
             (153, bytes([2]) * 65536), (0, bytes([3, 4, 5, 2, 7]) * 600))
    verify(name, table, large)
    assert special(name, table, ((0, b'\x00\x04'), (0, b'\x04\x00'))) == (1, 0)


def main():
    saved = []
    first = None
    for seed in (1, 2):
        name, table, histories = validate(seed)
        if first is not None:
            assert first[:2] == (name, table) and first[2] != histories
        first = name, table, histories
        saved.append(verify(name, table, histories))
        verify(name, table, histories[::-1])
        assert cases(seed) == {name: (table, histories)}
        draw = Random(seed).random
        noisy = tuple((int(draw() * 193), bytes(int(draw() * 8)
                       for _ in range(int(draw() * 800)))) for _ in range(96))
        saved.append(verify(name, table, noisy))
    boundaries(name, table)
    assert all(answer == expected for answer, expected in saved)
    print('All checks passed.')


if __name__ == '__main__':
    main()
