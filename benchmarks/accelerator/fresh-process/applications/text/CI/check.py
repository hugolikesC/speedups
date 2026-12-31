"""Small deterministic checks for the recipe search generator."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import generate


def check(seed, n, q):
    batch = generate(seed, n, q)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == generate(seed, n, q)
    data, requests = batch
    assert type(data) is bytes and len(data) == n
    assert all(c == 10 or 32 <= c <= 126 for c in data)
    assert type(requests) is tuple and len(requests) == q
    for request in requests:
        assert type(request) is tuple and len(request) == 3
        left, right, word = request
        assert type(left) is type(right) is int and 0 <= left <= right <= n
        assert type(word) is bytes and 1 <= len(word) <= 64
    if n >= 127 and q >= 30:
        words = [word for _, _, word in requests]
        assert b" and " in data
        assert len(set(words)) < q and len(set(map(len, words))) > 1
        assert sum(2 * (r - l) >= n for l, r, _ in requests) > q // 2
    if n == 3000 and q == 700:
        assert data == generate(seed, n, 0)[0]
        assert any(l == 0 and r == n for l, r, _ in requests)
        assert any(r - l <= 320 for l, r, _ in requests)
        assert words.count(b"and") > 1 and words.count(b"the") > 1
        assert any(len(word) >= 32 for word in words)
        assert any(w == b"ana" and b"banana" in data[l:r] for l, r, w in requests)


if __name__ == "__main__":
    for seed in (1, 2, 57):
        for n, q in ((1, 0), (1, 4), (2, 8), (63, 7), (64, 0), (65, 40),
                     (127, 30), (512, 140), (3000, 700)):
            check(seed, n, q)
    assert generate(1, 127, 30) != generate(2, 127, 30)
    print("Recipe search checks passed")
