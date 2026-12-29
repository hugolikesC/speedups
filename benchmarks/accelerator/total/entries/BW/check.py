"""Differential checks for the homogeneous, total two-stage map."""

import sys
from collections import Counter

from candidate import run


def exact(left, right):
    if type(left) is not type(right):
        return False
    if type(left) is tuple:
        return len(left) == len(right) and all(exact(x, y) for x, y in zip(left, right))
    return left == right


def check(items, prepare, finish):
    mids = tuple(map(prepare, items))
    expected = tuple(map(finish, mids))
    before, after = Counter(), Counter()

    def record_prepare(value):
        before[value] += 1
        return prepare(value)

    def record_finish(value):
        after[value] += 1
        return finish(value)

    assert exact(run(record_prepare, record_finish, items), expected)
    assert before <= Counter(items) and after <= Counter(mids)
    assert before.keys() == set(items) and after.keys() == set(mids)
    return before, after


def result(x):
    return (None, False, (), 0, b"", (True, (0,)), "ok")[x % 7]


def main():
    assert run(abs, str, (13, -13, 5)) == ("13", "13", "5")
    check((), abs, str)
    check((b"label",), bytes.upper, lambda x: ())
    for n in (2, 63, 64, 65, 511, 512, 513, 1025, 4095, 4096, 4097):
        check(tuple(range(n)), str, lambda x: (int(x), x))
        check(tuple(str(i % 13) for i in range(n)), int, result)

    # The first stage has no repeats and the second stage has only seven keys.
    unique = tuple(range(4096))
    first, second = check(unique, lambda x: x % 7, result)
    assert len(first) == len(unique) and max(second.values()) == 1

    # A new key at the last position of an otherwise cached block.
    late = (0, 1, 2, 3) * 255 + (0, 1, 2, 6)
    check(late, lambda x: x, result)
    check(tuple(range(len(late))), late.__getitem__, result)
    check((b"one", b"two", b"three") * 1800, bytes.upper, len)
    first, second = check((b"x",) * 131072, bytes.upper, lambda x: None)
    assert first == {b"x": 1} and second == {b"X": 1}

    # Mixed traffic, with a change of distribution in each direction.
    cold = tuple(range(1800))
    hot = (81, 82, 83) * 640
    check(cold + hot + cold[::-1], lambda x: x // 16, result)
    check(hot + cold + hot[::-1], lambda x: x // 16, result)
    # Repeated intermediate values outside every prefix sample.
    _, second = check(unique, lambda x: x if x % 512 < 64 else -1, result)
    assert second[-1] == 3584
    check(unique, lambda x: 0 if x % 512 < 64 else x, result)

    collisions = tuple((i % 7) * sys.hash_info.modulus for i in range(1100))
    check(collisions, lambda x: x, lambda x: x // sys.hash_info.modulus)
    check(tuple(range(len(collisions))), collisions.__getitem__, str)
    check(unique, lambda x: x % 7, lambda x: -x)


if __name__ == "__main__":
    main()
