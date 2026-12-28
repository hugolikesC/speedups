"""Independent small-state enumeration plus uninstrumented example replay."""

from itertools import product

from experiment import direct, examples, jumps, repair


def edits(data):
    # Restore after each write to cover every outgoing edge of this state.
    return tuple(edge for i, old in enumerate(data) for edge in ((i, 1 - old), (i, old)))


def first(data, pattern):
    for i in range(len(data) - len(pattern) + 1):
        if data[i:i + len(pattern)] == pattern:
            return i
    return -1


def binary():
    total = 0
    for n in range(1, 7):
        for state in product(range(2), repeat=n):
            writes = edits(state)
            for width in range(1, min(n, 4) + 1):
                for bits in product(range(2), repeat=width):
                    pattern = bytes(bits)
                    key = bits[0] if width == 1 else pattern
                    ref = bytearray(state)
                    expected = [first(ref, pattern)]
                    for i, x in writes:
                        ref[i] = x
                        expected.append(first(ref, pattern))
                    buf = bytearray(state)
                    got = repair(buf, iter(writes), buf.find, key, width, 0)
                    assert got == expected and buf == ref, (state, pattern)
                    total += len(writes)
    return total


def adjacent():
    total = 0
    for state in product(range(3), repeat=5):
        ref = list(state)
        writes = tuple(pair for i, old in enumerate(state) for x in range(3)
                       for pair in ((i, x), (i, old)))
        expected = []
        for step in range(len(writes) + 1):
            if step:
                i, x = writes[step - 1]
                ref[i] = x
            expected.append(next((j for j, (a, b) in enumerate(zip(ref, ref[1:]))
                                  if abs(a - b) > 1), -1))
        buf = list(state)
        assert repair(buf, writes, jumps(buf), 1, 2, 0) == expected and buf == ref
        total += len(writes)
    return total


def replay():
    for name, data, writes, bind, key, width in examples():
        ref = data.copy()
        expected = direct(ref, iter(writes), bind(ref), key)
        for floor in (0, 32):
            buf = data.copy()
            assert repair(buf, (), bind(buf), key, width, floor) == expected[:1]
            got = repair(buf, iter(writes), bind(buf), key, width, floor)
            assert got == expected and buf == ref, name


if __name__ == "__main__":
    replay()
    print("checked writes: binary", binary(), "adjacent", adjacent())
