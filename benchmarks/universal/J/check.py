"""Check the three numeric fixtures without any external runner."""
from collections import Counter
import re

from cases import cases


def reuse(fn, items, key):
    answers, firsts, memo = [], [], {}
    for pos, item in enumerate(items):
        k = item if key is None else key(item)
        if k not in memo:
            memo[k] = (pos, fn(item))
        first, value = memo[k]
        firsts.append(first)
        answers.append(value)
    return answers, firsts, len(memo)


def verify(seed):
    entries = list(cases(seed))
    assert len(entries) == len({row[0] for row in entries}) == 3
    grids = {}
    for name, fn, make_items, key in entries:
        assert re.fullmatch("j-[a-z0-9]+(?:-[a-z0-9]+)*", name)
        items, other = make_items(), make_items()
        assert type(items) is type(other) is list and items == other and items is not other
        identities = set(map(id, items))
        assert len(identities) == len(items) and identities.isdisjoint(map(id, other))
        direct = [fn(x) for x in items]
        reused, firsts, calls = reuse(fn, other, key)
        assert all(type(x) is int for x in direct)
        assert direct == reused and items == other == make_items()
        if name == "j-event-ms":
            assert len(items) == 8192 and calls == 7168
            for i, (row, answer) in enumerate(zip(items, direct)):
                assert type(row) is list and row[0] == i and key(row) == row[1]
                assert answer*1_000_000 <= row[1] < (answer+1)*1_000_000
                if i:
                    assert row[1] >= items[i-1][1]
            for i in range(0, len(items), 8):
                assert len(set(firsts[i:i+8])) == 7
        else:
            assert len(items) == 768 and calls == 480 and key is None
            counts = Counter(items)
            assert Counter(counts.values()) == {1: 384, 4: 96}
            for row, answer in zip(items, direct):
                x, y = row
                assert type(row) is tuple and (x.bit_length(), y.bit_length()) == (514, 512)
                assert (counts[row] == 4) == ((x != 4*y) == (name == "j-skew-grid"))
                while y:
                    x, y = y, x % y
                assert x == answer
            grids[name] = set(items[:192]), firsts
    assert grids["j-skew-grid"] == grids["j-aligned-grid"]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("run without -O to enable checks")
    for test_seed in (719, -1843, 2**72+45):
        verify(test_seed)
    print("All three workloads passed direct, reuse and fresh-input checks on three seeds.")
