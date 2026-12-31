"""Validate the example and count distinct trie prefixes independently."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def states(words):
    return 1 + sum(len({w[:depth] for w in words}) for depth in range(1, 65))


def check(n):
    case = example(n)
    assert type(case) is tuple and len(case) == 2 and case == example(n)
    data, requests = case
    assert type(data) is bytes and len(data) == 80
    assert type(requests) is tuple and len(requests) == min(n, 1024)
    for i, query in enumerate(requests):
        assert type(query) is tuple and len(query) == 3
        l, r, word = query
        assert type(l) is type(r) is int and (l, r) == (0, len(data))
        assert type(word) is bytes and len(word) == 64
        offsets = range(l, r - len(word) + 1)
        hits = tuple(s for s in offsets if data.startswith(word, s))
        assert hits == ((8,) if i + 1 == len(requests) else ())

    words = tuple(q[2] for q in requests)
    assert len({w[:4] for w in words}) == len(words)
    assert len({w[4:] for w in words}) == 1
    starts = sum(r - l + 1 - len(w) for l, r, w in requests)
    assert (starts > 2 * len(data)) == (len(words) >= 10)
    if n == 4096:
        assert starts == 17408
        prefixes = {w[:4] for w in words}
        assert sum(data[s:s + 4] in prefixes for s in range(17)) == 1
        assert states(words) == 62581
        assert states(tuple(w[::-1] for w in words)) == 2195


if __name__ == "__main__":
    for size in (1, 4, 9, 10, 127, 4096):
        check(size)
    print("OK")
