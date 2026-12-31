"""Verify case contracts and boundary effects by sliding one byte at a time."""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stress import cases


def reference(data, request):
    left, right, word = request
    window = data[left:right]
    return sum(window[i:i + len(word)] == word
               for i in range(len(window) - len(word) + 1))


def check_edges(label, data, queries):
    if label == "last-byte-tags":
        half = len(queries) // 2
        queries = tuple(x for pair in zip(queries[:half], queries[half:][::-1])
                        for x in pair)
        assert len({word for _, _, word in queries}) == 60
        assert len({word[:63] for _, _, word in queries}) == 1
    assert len(queries) % 4 == 0
    for offset in range(0, len(queries), 4):
        group = queries[offset:offset + 4]
        start, n, word = group[2]
        stop = start + len(word)
        assert n == len(data)
        assert group == ((0, stop - 1, word), (0, stop, word),
                         (start, n, word), (start + 1, n, word))
        if n > 1000 and offset % 44 and offset + 4 != len(queries):
            continue
        a, b, c, d = (reference(data, query) for query in group)
        match = int(data.startswith(word, start))
        assert b - a == c - d == match
        if label == "last-byte-tags":
            assert (a, b, c, d) == (0, 1, 1, 0)


def check():
    suite = tuple(cases())
    assert len(suite) == 12 and suite == tuple(cases())
    expected = {
        "empty-source": (0, 0, 0),
        "one-zero": (1, 0, 0, 0, 0, 1),
        "shared-byte": (2, 1, 1, 0, 1, 1, 0, 2),
        "short-by-one": (1, 0, 0, 0, 0, 1),
        "exactly-64": (1, 0, 0, 0, 0, 1, 1, 1),
    }
    labels, widths, alphabet = set(), set(), set()
    large = 0
    for triple in suite:
        assert type(triple) is tuple and len(triple) == 3
        label, data, queries = triple
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
        assert label not in labels
        labels.add(label)
        assert type(data) is bytes and len(data) <= 4096
        assert type(queries) is tuple and 0 < len(queries) <= 240
        alphabet.update(data)
        if len(data) >= 4000 and len(queries) == 240:
            large += 1
        for query in queries:
            assert type(query) is tuple and len(query) == 3
            left, right, word = query
            assert type(left) is int and type(right) is int
            assert 0 <= left <= right <= len(data)
            assert type(word) is bytes and 1 <= len(word) <= 64
            widths.add(len(word))
        if label in expected:
            assert tuple(reference(data, q) for q in queries) == expected[label]
        elif label == "all-zero-widths":
            for left, right, word in queries:
                assert reference(data, (left, right, word)) == max(0, right - left - len(word) + 1)
        else:
            check_edges(label, data, queries)
    assert large >= 2 and widths == set(range(1, 65))
    assert alphabet == set(range(256)) and set(expected) <= labels


if __name__ == "__main__":
    check()
    print("All twelve binary clipping cases passed.")
