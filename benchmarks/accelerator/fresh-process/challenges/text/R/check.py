"""Validate the batches and demonstrate the extra matches caused by joining."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def count(data, word):
    width = len(word)
    return sum(1 for i in range(len(data) - width + 1) if data[i:i + width] == word)


def pieces(data, requests, word):
    # Merge overlapping copies of a window, keeping touching windows separate.
    spans = sorted((l, r) for l, r, w in requests if w == word and l < r)
    left, right = spans[0]
    for l, r in spans[1:]:
        if l >= right:
            yield data[left:right]
            left, right = l, r
        else:
            right = max(right, r)
    yield data[left:right]


def main():
    batches = tuple(cases())
    assert len(batches) == 12 and batches == tuple(cases())
    assert len({label for label, _, _ in batches}) == 12
    answers = {}
    large = 0
    for batch in batches:
        assert type(batch) is tuple and len(batch) == 3
        label, data, requests = batch
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
        assert type(data) is bytes and len(data) <= 4096
        assert type(requests) is tuple and 1 <= len(requests) <= 240
        for req in requests:
            assert type(req) is tuple and len(req) == 3
            l, r, word = req
            assert type(l) is type(r) is int and 0 <= l <= r <= len(data)
            assert type(word) is bytes and 1 <= len(word) <= 64

        word = requests[0][2]
        parts = tuple(pieces(data, requests, word))
        assert len(parts) >= 2
        assert count(b"".join(parts), word) > sum(count(part, word) for part in parts)
        answers[label] = tuple(count(data[l:r], w) for l, r, w in requests)
        if len(data) == 4096 and len(requests) == 240:
            large += 1
            assert len(set(requests)) == 240
        if label == "no-sentinel":
            assert set(data) == set(range(256))
        if label == "all-lengths":
            assert {len(w) for _, _, w in requests} == set(range(1, 65))

    assert large == 2
    assert answers["short-halves"] == (0, 0, 0, 0)
    assert answers["touching-ranges"] == (0, 0, 1, 0, 0, 1)
    assert answers["single-gap"] == (0, 0, 1, 1, 0, 0)
    assert answers["dense-overlaps"] == (2, 2, 1, 1, 2, 2)
    assert answers["hidden-match"] == (0, 0, 1)
    assert answers["three-fragments"] == (1, 1, 0)
    assert answers["binary-seam"] == (1, 1, 2, 1, 2, 1)
    assert answers["no-sentinel"] == (0, 0, 0, 0, 1, 1, 1, 1, 1, 1)
    assert answers["edge-splits"] == (1, 1, 1)
    assert answers["all-lengths"][:2] == (17, 16)
    assert answers["long-periodic"][:2] == (992, 993)
    assert set(answers["long-sparse"]) == {0, 1}
    print("All twelve batches passed shape, repeatability and boundary checks.")


if __name__ == "__main__":
    main()
