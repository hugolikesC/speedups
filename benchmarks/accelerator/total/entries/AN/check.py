"""Check complete replies and separate call budgets for both stages."""

from collections import Counter
from sys import hash_info

from candidate import run


def check(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    raw_calls = Counter()
    final_calls = Counter()

    def first(key):
        raw_calls[key] += 1
        return prepare(key)

    def second(key):
        final_calls[key] += 1
        return finish(key)

    got = run(first, second, items)
    assert type(got) is tuple and len(got) == len(items)
    assert all(type(x) is type(y) and x == y for x, y in zip(got, expected))
    for calls, allowed in ((raw_calls, Counter(items)), (final_calls, Counter(prepared))):
        assert calls.keys() == allowed.keys()
        assert not calls - allowed
    return raw_calls, final_calls


def main():
    assert run(str, len, ()) == ()
    assert run(str, len, (143,)) == (3,)
    assert run(str.lower, str.encode, ("A", "a", "B")) == (b"a", b"a", b"b")
    for n in (0, 1, 15, 16, 17, 24, 25, 26, 63, 64, 65, 255, 256, 257, 4096):
        distinct = tuple(range(-n, 0))
        check(distinct, str, str.encode)
        check(distinct, lambda x: x % 7, lambda x: (None, False, (), 0)[x % 4])
        check(tuple(str(x % 29) for x in distinct), str.encode, bytes.upper)

    unique = tuple(range(1024))
    _, finishes = check(unique, lambda x: bytes([x % 5]), bytes.hex)
    assert len(finishes) == 5 and max(finishes.values()) == 1
    check(unique, lambda x: "", lambda x: None)

    # Unseen keys in the last gap force a lookup miss after a long prefix.
    sparse = tuple(x if 800 <= x < 990 else x % 3 for x in unique)
    calls, _ = check(sparse, lambda x: str(x % 7), str.encode)
    assert max(calls.values()) == 1
    _, calls = check(unique, sparse.__getitem__, lambda x: (False, None, ())[x % 3])
    assert max(calls.values()) == 1

    # Counterexample with unique sample keys but repetition in both gaps.
    def hidden(i):
        return i + 1 if i < 32 or 512 <= i < 544 or i >= 992 else 0

    check(unique, hidden, str)
    p = hash_info.modulus
    check((0, p, -p, 2 * p, -1, -2) * 80, str, int)
    check(unique, lambda x: (x % 6) * p, str)

    # Each invocation must do its own work, even for a constant batch.
    for _ in range(2):
        calls, finishes = check((b"tile",) * 131072, len, lambda x: ())
        assert calls == {b"tile": 1} and finishes == {4: 1}

    # The largest windowed job has 128 groups and samples only three.
    result = run(lambda x: x // 1024, int.__neg__, tuple(range(131072)))
    assert type(result) is tuple and len(result) == 131072
    assert all(v == -(i // 1024) for i, v in enumerate(result))


if __name__ == "__main__":
    main()
    print("Two-stage checks passed.")
