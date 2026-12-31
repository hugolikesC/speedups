"""Check the exposed windows and the effect of removing the intervening gaps."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def check(n):
    sample = example(n)
    assert type(sample) is tuple and len(sample) == 2 and sample == example(n)
    data, requests = sample
    assert type(data) is bytes and len(data) == 744 + 6 * n <= 32768
    assert type(requests) is tuple and len(requests) == len(set(requests)) == 768
    assert len({(l, r) for l, r, _ in requests}) == 48
    assert len({q[2] for q in requests[:128]}) == 16

    spans = []
    for query in requests:
        assert type(query) is tuple and len(query) == 3
        left, right, word = query
        assert type(left) is int and type(right) is int and 0 <= left < right <= len(data)
        assert type(word) is bytes and 1 <= len(word) <= 64
        assert word == b"\xff" * len(word)
        assert right - left == 128 and right - left - len(word) >= 16
        if not spans or left > spans[-1][1]:
            spans.append((left, right))
        else:
            spans[-1] = (spans[-1][0], max(right, spans[-1][1]))
    assert len(spans) == 3 and all(b - a == 248 for a, b in spans)
    assert spans[0][0] == 0 and spans[-1][1] == len(data)
    assert sum(len(q[2]) for q in requests) == 6528
    assert sum(r - l - len(w) + 1 for l, r, w in requests) == 92544

    packed = b"".join(data[a:b] for a, b in spans)
    assert len(packed) == 744
    # A real new match crosses the first seam but lies in no translated query.
    assert packed[240:256] == b"\xff" * 16 and data[240:256] != packed[240:256]
    for left, right, word in requests:
        patch = next(i for i, (a, b) in enumerate(spans) if a <= left and right <= b)
        offset = left - spans[patch][0]
        start = patch * 248 + offset
        assert data[left:right] == packed[start:start + 128]
        m = len(word)
        if patch == 0:
            expected = max(0, offset + 8 - m + 1)
        elif patch == 1:
            expected = max(0, 8 - offset - m + 1)
        else:
            expected = 16 * max(0, 4 - m + 1)
        assert sum(data.startswith(word, p) for p in range(left, right - m + 1)) == expected


if __name__ == "__main__":
    for n in (1, 4, 127, 4096):
        check(n)
    print("All four scanline cases passed")
