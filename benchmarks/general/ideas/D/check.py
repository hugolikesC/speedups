"""Differential, coverage, gate and observer checks for short queues."""

import importlib.util
from operator import add, or_
from pathlib import Path
from random import Random


def intervals(n):
    for a in range(n + 1):
        for b in range(a, n + 1):
            yield a, b


def verify(m, start, jobs):
    # Each original or inserted item carries its own distinct tag.
    current = tuple(start)
    versions, answers = [], []
    for a, b, patch, lo, hi in jobs:
        assert 0 <= a <= b <= len(current)
        current = current[:a] + patch + current[b:]
        assert 0 <= lo <= hi <= len(current)
        versions.append(list(current))
        answers.append(current[lo:hi])
    union = {item for answer in answers for item in answer}
    volume = sum(map(len, answers))
    saved = volume - len(union)
    raw = m._many(len(start), jobs, [])
    plans = [raw]
    if len(jobs) == 2:
        pair = m._pair(*jobs)
        assert len(pair) <= 6
        plans.append(pair)
    for parts in plans:
        assert len(parts) <= 1 + 5 * len(jobs)
        assert sum(n for n, _ in parts) == len(union)
        seen = []

        def ordered(data, lo, hi):
            assert lo < hi
            seen.extend(data[lo:hi])
            return tuple(data[lo:hi])

        live = list(start)
        stream = m._replay(live, jobs, ordered, add, (), parts)
        retained = []
        for version, expected in zip(versions, answers):
            actual = next(stream)
            assert live == version and actual == expected
            retained.append(actual)
        assert not list(stream) and retained == answers
        assert set(seen) == union and len(seen) == len(union)

    for grain in (0, 1, 32):
        used = sum(mask.bit_count() for _, mask in plans[-1])
        should = (2 <= len(jobs) <= 8 and 8 * saved > volume
                  and saved >= grain * max(len(jobs), used))
        assert (m._choose(len(start), jobs, grain) is not None) == should

    def contains(data, lo, hi):
        return any(data[i] % 7 == 0 for i in range(lo, hi))

    live = list(start)
    replies = m.coalesce(live, jobs, contains, or_, False, grain=0, done=bool)
    assert live == list(start)
    for version, expected in zip(versions, answers):
        reply = next(replies)
        assert live == version and reply is contains(expected, 0, len(expected))
    assert not list(replies)


def pairs(m):
    tried = 0
    for n in range(4):
        for a, b in intervals(n):
            for width in range(4):
                patch = tuple(range(n, n + width))
                for x, y in intervals(n):
                    for u, v in intervals(n + width - b + a):
                        verify(m, tuple(range(n)),
                               [(0, 0, (), x, y), (a, b, patch, u, v)])
                        tried += 1
    return tried


def random_queues(m):
    tried = 0
    for seed in (1, 2):
        rng = Random(seed)
        for _ in range(400):
            n = fresh = rng.randrange(40)
            start = tuple(range(n))
            jobs = []
            for _ in range(rng.randrange(11)):
                a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
                if rng.randrange(2):
                    b = a
                width = rng.choice((0, 0, 1, 4, 9, 20))
                patch = tuple(range(fresh, fresh + width))
                fresh += width
                n += width - (b - a)
                lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
                if rng.randrange(3) == 0:
                    lo, hi = 0, n
                jobs.append((a, b, patch, lo, hi))
            verify(m, start, jobs)
            tried += 1
    return tried


def observers(m):
    def text(data, lo, hi):
        return bytes(data[lo:hi])

    original = bytearray(b"abcd")
    jobs = [(0, 0, b"", 0, 4), (1, 2, b"X", 0, 4),
            (1, 2, b"b", 1, 4), (1, 1, b"", 1, 1)]
    first = m.coalesce(original, jobs, text, add, b"", grain=0)
    other = original.copy()
    second = m.coalesce(other, jobs, text, add, b"", grain=0)
    one = next(first)
    two = next(first)
    assert one == b"abcd" and two == b"aXcd" and original == b"aXcd"
    assert other == b"abcd"
    first.close()
    assert original == b"aXcd"
    assert list(second) == [one, two, b"bcd", b""] and other == b"abcd"

    # A real None summary must remain distinguishable from an unfilled slot.
    reads = []

    def nothing(data, lo, hi):
        reads.append((lo, hi))
        return None

    jobs = [(0, 0, (), 0, 512)] * 3
    result = list(m.coalesce(list(range(512)), jobs, nothing, lambda x, y: None, None))
    assert result == [None] * 3 and reads == [(0, 512)]


def main():
    if not __debug__:
        raise SystemExit("Run the checks with assertions enabled.")
    source = Path(__file__).resolve().with_name("experiment.py")
    spec = importlib.util.spec_from_file_location("_queued_reads", source)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    count, random_count = pairs(m), random_queues(m)
    observers(m)
    print(f"Passed {count} exhaustive pairs, {random_count} generated queues,"
          " coverage, gates, short circuits and observer checks")


if __name__ == "__main__":
    main()
