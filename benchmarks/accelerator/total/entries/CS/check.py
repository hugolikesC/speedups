"""Check exact restoration and both callback budgets."""

from collections import Counter
from sys import hash_info

from candidate import run


def check(items, prepare, finish):
    first = Counter()
    second = Counter()

    def before(item):
        first[item] += 1
        return prepare(item)

    def after(key):
        second[key] += 1
        return finish(key)

    output = run(before, after, items)
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    assert type(output) is tuple and len(output) == len(items)
    assert all(type(a) is type(b) and a == b for a, b in zip(output, expected))
    assert first <= Counter(items) and second <= Counter(middle)
    return first, second


def same(x):
    return x


def false_values(x):
    return (None, False, (), 0, "", b"")[x % 6]


class Result(tuple):
    __slots__ = ()
    __hash__ = None


class Opaque:
    def __getattribute__(self, name):
        raise AssertionError("callback inspection")

    def __call__(self, key):
        return key


def main():
    assert run(lambda n: n // 10, lambda p: f"Tray {p + 1}", (8, 21, 9, 8)) == (
        "Tray 1", "Tray 3", "Tray 1", "Tray 1")
    check((), same, same)
    check((b"solo",), len, false_values)
    for n in (31, 32, 63, 64, 65, 255, 256, 257, 2051):
        unique = tuple(range(n))
        check(unique, lambda i: str(2**112 - i), lambda s: s.encode("ascii"))
        check(unique, lambda i: i % 6, false_values)
        check(tuple(i % 9 for i in unique), lambda i: i % 6, false_values)

    # Each special block can have a different first occurrence of its last key.
    pairs = tuple(x for cut in range(65) for x in (b"a",) * cut + (b"b",) * (64 - cut))
    broken = ((b"a",) * 20 + (b"c",) * 4 + (b"b",) * 40
              + (b"a",) * 10 + (b"b",) * 8 + (b"a",) * 30 + (b"b",) * 16
              + (b"a",) * 31 + (b"c",) + (b"a",) * 32)
    blocks = (b"x",) * 8192 + pairs + broken + (b"z",) * 4101
    check(blocks, lambda b: b.decode("ascii"), lambda s: (s, len(s)))
    check(tuple(range(len(blocks))), blocks.__getitem__, lambda b: b + b)
    check(blocks, same, lambda x: Result((x,)))
    assert run(Opaque(), Opaque(), blocks) == blocks

    records = tuple(range(4096))
    a, b = check(records, lambda i: i // 128, false_values)
    assert len(a) == len(records) and sum(b.values()) == 32
    check(records, lambda i: b"common", lambda x: False)
    check((0, 0) + records[2:], same, same)
    check(("iris", "lily", "rose", "lily") * 500, len, false_values)
    m = hash_info.modulus
    check((-m, 0, m, 2 * m) * 350, same, lambda v: v + 1)
    check((b"flat",) * 131072, len, lambda n: ())
    print("Passed exact values, run boundaries, collision and callback budget checks.")


if __name__ == "__main__":
    main()
