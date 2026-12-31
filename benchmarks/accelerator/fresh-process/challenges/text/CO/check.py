"""Validate the twelve inputs and selected overlapping occurrence counts."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def reference(data, request):
    left, right, word = request
    window = data[left:right]
    return sum(window.startswith(word, i) for i in range(len(window)))


def check_shapes(family):
    assert len(family) == 12
    labels = set()
    for case in family:
        assert type(case) is tuple and len(case) == 3
        label, data, requests = case
        assert type(label) is str and re.fullmatch(r"[a-z][a-z0-9_-]{1,40}", label)
        assert label not in labels
        labels.add(label)
        assert type(data) is bytes and len(data) <= 4096
        assert type(requests) is tuple and 0 < len(requests) <= 240
        for request in requests:
            assert type(request) is tuple and len(request) == 3
            left, right, word = request
            assert type(left) is int and type(right) is int
            assert 0 <= left <= right <= len(data)
            assert type(word) is bytes and 1 <= len(word) <= 64
    assert sum(len(d) >= 4000 and len(q) == 240 for _, d, q in family) >= 2


def check_cuts(data, requests):
    assert len(requests) % 8 == 0
    for i in range(0, len(requests), 8):
        group = requests[i:i + 8]
        word = group[0][2]
        assert all(w == word for _, _, w in group)
        left, right, _ = group[1]
        assert data[left:right] == word
        assert group[0][:2] == (0, len(data))
        assert group[2][:2] == (left, right - 1)
        assert group[3][:2] == (left + 1, right)
        assert group[4][0] == group[5][0] <= left
        assert (group[4][1], group[5][1]) == (right, right - 1)
        assert group[6][1] == group[7][1] >= right
        assert (group[6][0], group[7][0]) == (left, left + 1)
        # Sample the first, second and last anchors on the larger inputs.
        if len(data) > 1024 and i not in (0, 8, len(requests) - 8):
            continue
        counts = tuple(reference(data, q) for q in group)
        assert counts[0] >= 1 and counts[1:4] == (1, 0, 0)
        assert counts[4] == counts[5] + 1
        assert counts[6] == counts[7] + 1


def main():
    family = tuple(cases())
    check_shapes(family)
    assert family == tuple(cases())
    tiny = {
        "empty-text": (0, 0),
        "single-high": (1, 0, 0, 0, 0),
        "overlap-three": (3, 1, 2, 2, 0, 0, 0, 3),
        "short-text": (0, 1, 0, 0, 2),
    }
    first_hits = {"two-phases": 4, "max-word": 2, "long-unary": 4033, "long-phases": 1344}
    for label, data, requests in family:
        if label in tiny:
            assert tuple(reference(data, q) for q in requests) == tiny[label]
            continue
        if label == "only-short-windows":
            for left, right, word in requests:
                assert right - left < len(word) and word in data
                assert reference(data, (left, right, word)) == 0
            continue
        if label == "one-break":
            for i in range(0, 16, 4):
                total, before, after, crossing = (
                    reference(data, q) for q in requests[i:i + 4]
                )
                assert total == before + after and crossing == 0
            requests = requests[16:]
            assert all(reference(data, q) == 1 for q in requests[::8])
        if label == "byte-runs":
            assert set(data) == set(range(256))
        if label in first_hits:
            assert reference(data, requests[0]) == first_hits[label]
        check_cuts(data, requests)
    print("Validated 12 cases and", sum(len(q) for _, _, q in family), "requests")


if __name__ == "__main__":
    main()
