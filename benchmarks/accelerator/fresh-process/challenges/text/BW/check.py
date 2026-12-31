"""Check the case contract and selected overlapping counts."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def direct(data, left, right, word):
    count = 0
    for start in range(left, right - len(word) + 1):
        if data[start:start + len(word)] == word:
            count += 1
    return count


def check_shape(case):
    assert type(case) is tuple and len(case) == 3
    label, data, requests = case
    assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
    assert type(data) is bytes and len(data) <= 4096
    assert type(requests) is tuple and 1 <= len(requests) <= 240
    for request in requests:
        assert type(request) is tuple and len(request) == 3
        left, right, word = request
        assert type(left) is int and type(right) is int
        assert 0 <= left <= right <= len(data)
        assert type(word) is bytes and 1 <= len(word) <= 64
    words = tuple(request[2] for request in requests)
    assert any(word[i:] in words for word in words for i in range(1, len(word)))


def check_counts(label, data, requests):
    if label == "nested":
        assert tuple(direct(data, *q) for q in requests) == (3, 5, 1, 4, 1, 0, 1, 3)
    if label == "alternating":
        assert tuple(direct(data, *q) for q in requests) == (
            2, 1, 1, 1, 0, 3, 2, 2, 1, 0, 3, 3, 2, 1, 0, 4, 3, 3, 1, 0,
        )
    if label == "alphabet":
        assert all(i in data for i in range(256))

    # A one-byte trim removes only the match touching that edge, if any.
    sample = requests if len(data) <= 300 else requests[::29] + requests[-1:]
    for left, right, word in sample:
        count = direct(data, left, right, word)
        if left < right:
            trim_left = direct(data, left + 1, right, word)
            trim_right = direct(data, left, right - 1, word)
            assert count - trim_left == int(data.startswith(word, left, right))
            assert count - trim_right == int(data.endswith(word, left, right))
        if label == "deep-chain":
            assert count == right - left - len(word) + 1
        if label == "fan-in":
            if len(word) == 64:
                assert count == (1 if left == 0 else 0)
            else:
                assert count == 64 * (1 + (63 - len(word)) // 3)
        if label == "four-phases":
            phase = data[:len(word) + 3].index(word)
            first = left + (phase - left) % 4
            assert count == 1 + (right - len(word) - first) // 4


def main():
    batch = tuple(cases())
    assert len(batch) == 12 and batch == tuple(cases())
    for case in batch:
        check_shape(case)
        check_counts(*case)
    labels = tuple(case[0] for case in batch)
    assert all(labels.count(label) == 1 for label in labels)
    assert sum(1 for _, data, qs in batch if len(data) == 4096 and len(qs) == 240) >= 2
    print("Verified 12 deterministic cases, shared suffixes and sample counts.")


if __name__ == "__main__":
    main()
