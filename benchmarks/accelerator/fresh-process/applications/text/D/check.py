"""Small deterministic checks of the build capture and query schema."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import generate


def check(seed, n, q):
    batch = generate(seed, n, q)
    assert type(batch) is tuple and len(batch) == 2
    assert batch == generate(seed, n, q)
    data, requests = batch
    assert type(data) is bytes and len(data) == n
    assert type(requests) is tuple and len(requests) == q
    for request in requests:
        assert type(request) is tuple and len(request) == 3
        left, right, word = request
        assert type(left) is type(right) is int and 0 <= left <= right <= n
        assert type(word) is bytes and 1 <= len(word) <= 64

    if n == 127:
        assert b" job=" in data and b" result=" in data and b"ms\n" in data
    if n == 3000 and q == 700:
        lines = data.split(b"\n")[:-1]
        jobs = [line.split(b" job=")[1].split(b" ")[0] for line in lines]
        assert len(set(jobs)) == len(lines) and len(lines) > 1
        assert all(job.isdigit() and len(job) == 7 for job in jobs)
        words = [word for _, _, word in requests]
        assert len(set(words)) * 5 > 4 * q
        lengths = set(map(len, words))
        assert len(lengths) >= 20 and min(lengths) <= 2 and max(lengths) >= 60
        assert sum(b"job=" in word for word in words) * 5 > 4 * q
        assert any(a == 0 and b == n for a, b, _ in requests)
        assert any(0 < a < b < n for a, b, _ in requests)


if __name__ == "__main__":
    for seed in (1, 2, 509, 1729):
        for n, q in ((1, 0), (1, 4), (51, 1), (127, 30), (3000, 700)):
            check(seed, n, q)
        assert generate(seed, 127, 0)[0] == generate(seed, 3000, 7)[0][:127]
    assert generate(1, 127, 30) != generate(2, 127, 30)
    print("OK - deterministic capture, exact sizes, windows and varied rare terms")
