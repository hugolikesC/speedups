"""Check departure selection, schedule consistency and ordered answers."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _connection, direct, generate


def schema(job, n, m, horizon):
    assert type(job) is tuple and len(job) == 3
    nxt, cost, requests = job
    assert type(nxt) is type(cost) is type(requests) is tuple
    assert len(nxt) == len(cost) == n and len(requests) == m
    assert all(type(s) is int and 0 <= s < n for s in nxt)
    assert all(type(c) is int and -1800 < c <= 1000000 for c in cost)
    for request in requests:
        assert type(request) is tuple and len(request) == 2
        s, k = request
        assert type(s) is type(k) is int
        assert 0 <= s < n and horizon // 2 <= k <= horizon
    if requests:
        assert requests[0][1] == horizon


def timetable_checks():
    # A departure at 48 minutes plus 13 minutes of travel and walking
    # reaches the connection at minute 1. The next service leaves at 3.
    assert _connection(2880, 660, 120, (0, 180, 900, 2400)) == (1, -900)
    for slots in ((0,), (120, 1200, 2880), (300, 1800, 3300)):
        for start in (0, 180, 600, 2220, 2880, 3599):
            for ride, walk in ((900, 300), (600, 120), (1440, 180)):
                earliest = start + ride + walk
                # List departures on an absolute clock, including the next two hours.
                leave, index = min((hour * 3600 + t, i)
                                   for hour in range(3) for i, t in enumerate(slots)
                                   if hour * 3600 + t >= earliest)
                assert _connection(start, ride, walk, slots) == (index, leave - start - 1800)


def check_cycles(nxt, cost):
    # A return to the identical departure slot takes a whole number of hours.
    seen = set()
    for root in range(len(nxt)):
        if root in seen:
            continue
        entered = {}
        clock = 0
        s = root
        while s not in seen:
            entered[s] = clock
            seen.add(s)
            clock += 1800 + cost[s]
            s = nxt[s]
        if s in entered:
            assert (clock - entered[s]) % 3600 == 0


def reference(nxt, cost, requests):
    edges = tuple(zip(nxt, (delta + 1800 for delta in cost)))
    result = []
    for s, k in requests:
        assert k <= 100
        elapsed = 0
        left = k
        while left:
            s, time_taken = edges[s]
            elapsed += time_taken
            left -= 1
        result.append((s, elapsed - k * 1800))
    return tuple(result)


def hand_example():
    # Minute 45 on a feeder connects at minute 28 of the following hour.
    # The circuit has departures at 05, 28 and 47. A lap takes 60 minutes
    # against a 90 minute target, recovering 1800 seconds per circuit.
    job = ((1, 2, 0, 1), (-420, -660, -720, 780),
           ((3, 0), (3, 1), (3, 2), (3, 4), (1, 3), (0, 5), (3, 4)))
    want = ((3, 0), (1, 780), (2, 120), (1, -1020), (1, -1800), (2, -2880), (1, -1020))
    assert direct(*job) == want == reference(*job)


def fixed_inputs(job):
    return job[0], job[1], tuple(start for start, _ in job[2])


def main():
    timetable_checks()
    hand_example()
    for seed in (-17, 0, 1, 59, 148, 8010):
        for n in (1, 2, 5, 27, 68, 151, 412):
            for m in (0, 1, 23):
                baseline = generate(seed, n, m, 0)
                check_cycles(*baseline[:2])
                for horizon in (0, 1, 8, 47):
                    job = generate(seed, n, m, horizon)
                    schema(job, n, m, horizon)
                    assert job == generate(seed, n, m, horizon)
                    assert fixed_inputs(job) == fixed_inputs(baseline)
                    replies = direct(*job)
                    assert type(replies) is tuple and replies == reference(*job)
                    assert all(type(r) is tuple and len(r) == 2 and
                               type(r[0]) is type(r[1]) is int for r in replies)

    for seed in (6, 120):
        job = generate(seed, 1537, 300, 10**15)
        schema(job, 1537, 300, 10**15)
        assert job == generate(seed, 1537, 300, 10**15)
        assert fixed_inputs(job) == fixed_inputs(generate(seed, 1537, 300, 0))
        assert len(set(job[0])) < 1537 and min(job[1]) < 0 < max(job[1])
        assert len({k for _, k in job[2]}) > 1 and len({s for s, _ in job[2]}) > 1
    a, b = generate(1, 128, 24, 10), generate(2, 128, 24, 10)
    assert all(x != y for x, y in zip(fixed_inputs(a), fixed_inputs(b)))


if __name__ == "__main__":
    main()
