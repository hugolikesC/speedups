"""Check the workload contract and independent match counts."""

from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def plain(data, request):
    l, r, word = request
    return sum(
        data[i:i + len(word)] == word
        for i in range(l, r - len(word) + 1)
    )


def count(data, request):
    l, r, word = request
    total = 0
    while (start := data.find(word, l, r)) >= 0:
        total += 1
        l = start + 1
    return total


def check():
    batch = tuple(cases())
    assert len(batch) == 12 and batch == tuple(cases())
    results = {}
    for case in batch:
        assert type(case) is tuple and len(case) == 3
        label, data, requests = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
        assert label not in results
        assert type(data) is bytes and len(data) <= 4096
        assert type(requests) is tuple and len(requests) <= 240
        for req in requests:
            assert type(req) is tuple and len(req) == 3
            l, r, word = req
            assert type(l) is int and type(r) is int and 0 <= l <= r <= len(data)
            assert type(word) is bytes and 1 <= len(word) <= 64
        assert 4 * len({w for _, _, w in requests}) >= 3 * len(requests)
        counts = tuple(count(data, req) for req in requests)
        results[label] = counts
        # Enumerate all starts in the small texts and sample the larger ones.
        step = 1 if len(data) <= 256 else 19
        for i in range(0, len(requests), step):
            assert counts[i] == plain(data, requests[i]), (label, i)
        if label == "all_bytes":
            assert set(data) == set(range(256))
            assert counts == tuple(int(w[-1] % 4 in (0, 3)) for _, _, w in requests)
        if label == "shared_guards":
            assert counts == tuple(int(sum(w[31:33]) % 2 == 0) for _, _, w in requests)

    assert results["empty_text"] == (0, 0, 0)
    assert results["short_runs"] == (4, 2, 1, 0, 0, 8, 1, 2, 1)
    assert results["packet_prefix"] == (1, 0, 0, 1, 1, 1, 0, 0, 2, 0)
    assert results["nested_prefix"] == tuple(
        4 - (width % 3 == 0) - width % 2
        for width in range(1, 65) for _ in range(3)
    )
    dense = results["dense_prefix"]
    assert dense[0] == 64 and dense.count(1) == 63 and dense.count(0) == 176

    pairs = {name: (data, reqs) for name, data, reqs in batch}
    for family in ("packet", "periodic", "nested", "dense"):
        head, tail = family + "_prefix", family + "_suffix"
        data, requests = pairs[head]
        text, reflected = pairs[tail]
        assert text == data[::-1]
        assert reflected == tuple(
            (len(data) - r, len(data) - l, w[::-1]) for l, r, w in requests
        )
        assert results[head] == results[tail]
    print("Validated 12 cases and four reversal pairs.")


if __name__ == "__main__":
    check()
