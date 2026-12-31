"""Check catalogue generation and the boundaries of literal searches."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def check(seed, n, q):
    result = generate(seed, n, q)
    assert type(result) is tuple and len(result) == 2
    data, requests = result
    assert type(data) is bytes and len(data) == n and data.isascii()
    assert type(requests) is tuple and len(requests) == q
    assert result == generate(seed, n, q)

    previous = None
    for line in data.split(b"\n")[:-1]:
        section, title, press, number = line.split(b"\t")
        assert section.isalpha() and b" " in title and press
        assert len(number) == 6 and number.isdigit()
        assert previous is None or int(number) == previous + 1
        previous = int(number)

    for request in requests:
        assert type(request) is tuple and len(request) == 3
        l, r, word = request
        assert type(l) is int and type(r) is int and 0 <= l < r <= n
        assert type(word) is bytes and 1 <= len(word) <= 64
        assert l == 0 or data[l - 1] == 10
        assert r == n or data[r - 1] == 10
        assert word.isascii() and b"\n" not in word

    if q >= 30:
        assert len({len(word) for _, _, word in requests}) > 1
    if n == 3000 and q == 700:
        assert any(l == 0 and r == n for l, r, _ in requests)
        assert any(0 < l < r < n for l, r, _ in requests)
        assert generate(seed, n, 12) == (data, requests[:12])
        assert generate(seed, 127, 0)[0] == data[:127]


if __name__ == "__main__":
    for seed in (1, 2, 3):
        for n, q in ((1, 0), (1, 4), (19, 1), (127, 30), (678, 0), (3000, 700)):
            check(seed, n, q)
    assert len({generate(seed, 3000, 0)[0] for seed in (1, 2, 3)}) == 3
