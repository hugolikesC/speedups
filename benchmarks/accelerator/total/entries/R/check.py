"""Deterministic whole-result and call-budget checks."""

from collections import Counter

from candidate import run


def check(items, prepare, finish):
    raw_calls, final_calls = Counter(), Counter()

    def first(item):
        raw_calls[item] += 1
        return prepare(item)

    def last(key):
        final_calls[key] += 1
        return finish(key)

    keys = tuple(map(prepare, items))
    expected = tuple(map(finish, keys))
    result = run(first, last, items)
    assert type(result) is tuple and len(result) == len(items)
    assert all(type(x) is type(y) and x == y for x, y in zip(result, expected))
    assert raw_calls <= Counter(items)
    assert final_calls <= Counter(keys)
    return raw_calls, final_calls


class Opaque:
    def __getattribute__(self, name):
        raise AssertionError("inspected the supplied callable")

    def __call__(self, key):
        return key + 7


def main():
    assert run(int, str, ()) == ()
    assert run(int, str, (b"003",)) == ("3",)
    assert run(str.lower, str.upper, ("a", "B", "a")) == ("A", "B", "A")
    check(tuple(f"lot {i}" for i in range(513)), str.encode, bytes.upper)
    check((-1, -2) * 500, str, str.encode)  # Colliding integer hashes.

    one, two = check((b"repeat",) * 301, len, lambda n: None)
    assert one == {b"repeat": 1} and two == {6: 1}
    one, two = check(tuple(range(2048)), lambda i: b"row%d" % (i % 5),
                     lambda word: word * 128)
    assert len(one) == 2048 and sum(two.values()) == 5
    one, two = check(tuple(range(37)) * 50 + (14,) * 400, lambda i: str(i % 3), str.upper)
    assert sum(one.values()) == 37 and sum(two.values()) == 3

    # Partial repetition exercises the call-local finish cache.
    rows = tuple(range(64))
    _, calls = check(rows, lambda i: i % 48, lambda i: (None, False, (), 0)[i % 4])
    assert calls == Counter(range(48))
    assert run(lambda i: i % 48, Opaque(), rows) == tuple(i % 48 + 7 for i in rows)
    visits = []

    def render(key):
        visits.append(key)
        return key

    for _ in range(2):
        visits.clear()
        assert run(lambda i: i % 48, render, rows) == tuple(i % 48 for i in rows)
        assert Counter(visits) == Counter(range(48))

    # A blind spot of the sample. Every inspected position has a distinct key.
    def hidden(i):
        return i if i < 32 or i >= 992 or i % 32 == 0 else -1

    _, calls = check(tuple(range(1024)), hidden, lambda i: (i,) * 8)
    assert calls[-1] == 930

    # Exercise expansion at the maximum size with mixed false-valued answers.
    answers = (False, 0, (), None)
    one, two = check((b"2", b"1", b"0", b"3") * 32768, int, answers.__getitem__)
    assert sum(one.values()) == sum(two.values()) == 4
    print("All mapping and call-budget checks passed.")


if __name__ == "__main__":
    main()
