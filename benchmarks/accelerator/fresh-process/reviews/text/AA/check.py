"""Check all byte starts independently of record alignment."""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from worst import example


def check(n):
    job = example(n)
    assert type(job) is tuple and len(job) == 2 and job == example(n)
    data, requests = job
    assert type(data) is bytes and len(data) == 8 * n <= 32_768
    assert type(requests) is tuple and len(requests) == (n + 3) // 4 <= 1024
    assert len(set(requests)) == len(requests)
    rounds, partial = divmod(n, len(requests))
    windows = Counter(data[i:i + 8] for i in range(len(data) - 7))
    for i, record in enumerate(requests):
        assert type(record) is tuple and len(record) == 3
        left, right, word = record
        assert type(left) is type(right) is int
        assert left == 0 and right == len(data)
        assert type(word) is bytes and len(word) == 8
        assert word == b"ID" + str(i).zfill(5).encode("ascii") + b"\n"
        assert windows[word] == rounds + (i < partial)
    if n == 4096:
        assert sum(windows.values()) == 32_761
        assert sum(windows.values()) * len(requests) == 33_547_264


if __name__ == "__main__":
    for size in (1, 4, 127, 4096):
        check(size)
    print("All check-in log cases passed.")
