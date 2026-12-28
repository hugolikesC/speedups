"""Check profiles and protocol helpers without opening test programs or taking timings."""
from collections import Counter
from itertools import permutations
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import development
import tables
import trial
from trial import METHODS, e, t


class Split:
    def __init__(self, scan, merge):
        self.scan, self.merge = scan, merge

    def apply(self, data):
        mid = len(data) // 2
        return self.merge(self.scan(data[:mid]), self.scan(data[mid:]))


def laws(scan, merge):
    for doc in (b"", b"\r\n", b" \tA\x00\r\nB ", bytes(range(256)), b"\xff" * 41):
        answer = scan(doc)
        for i in range(len(doc) + 1):
            j = (len(doc) + i) // 2
            a, b, c = scan(doc[:i]), scan(doc[i:j]), scan(doc[j:])
            t.need(trial.same(answer, merge(merge(a, b), c)), "left association")
            t.need(trial.same(answer, merge(a, merge(b, c))), "right association")


def profiles(seed):
    streams = development.cases(seed)
    t.need(tuple(streams) == development.PROFILES and len(streams) == 6, "profile names")
    digests = []
    for label, sample in streams.items():
        scan, merge, docs = sample
        n, size = len(docs), sum(map(len, docs))
        t.need(type(docs) is list and all(type(d) is bytes for d in docs), label)
        t.need(48 <= n <= 88 and 1_000_000 <= size <= 8_000_000, label)
        t.need(max(map(len, docs)) <= 196608 and len(set(map(len, docs))) > 1, label)
        laws(scan, merge)
        expected = list(map(scan, docs))
        trial.compare(trial.run(Split, sample), expected, label)
        work = trial.observed(Split, sample, expected, label)
        t.need(work == dict(scan_calls=2*n, scanned_bytes=size, merge_calls=n), label)
        digests.append(e.answers(docs, bytes))
    return digests


def clock_boundary():
    events = []
    fake_stamps = iter((100, 130, 160))

    def stamp():
        events.append("read clock")
        return next(fake_stamps)

    class Recorder:
        def __init__(self, scan, merge):
            events.append("start")

        def apply(self, data):
            events.append(data)
            return (data,)

        def __del__(self):
            events.append("release")

    with patch.object(trial, "perf_counter_ns", stamp):
        pair, answers = trial.timed(Recorder, (None, None, [b"A", b"B", b""]))
    t.need(pair == [60, 30] and answers == [(b"A",), (b"B",), (b"",)], "clock scope")
    t.need(events == ["read clock", "start", b"A", "read clock", b"B", b"", "release", "read clock"],
           "fresh engine through release")


def protocol():
    key = "toy-stream/1"
    warm, *rows = e.orders(key, METHODS)
    t.need(tuple(warm) == METHODS and len(rows) == 8, "schedule")
    t.need(all(Counter(col) == Counter(METHODS) for col in zip(*rows, strict=True)), "positions")
    pairs = Counter(p for row in rows for p in zip(row, row[1:]))
    t.need(pairs == Counter(permutations(METHODS, 2)), "adjacent methods")
    t.need(not trial.same((1, (False,)), (1, (0,))), "nested scalar type")
    t.need(not trial.same((True,), [True]), "container type")
    n = 2**58
    case = dict(order=[warm, *rows], ns={m: [[n + i, 1] for i in range(8)] for m in METHODS})
    e.check_times(key, case, METHODS)
    t.need(e.twice_median(case, "T") == 2*n + 7, "half nanosecond")
    t.need(trial.select({key: case})[0] == "T", "alphabetical tie")
    case["ns"]["X"][3] = [n + 2, 2]
    t.need(trial.select({key: case})[0] == "X", "exact integer selection")
    scores = [dict(T=2, Whole=v) for v in (1, 2, 4)]
    t.need(tables.contrast(scores, "T", "Whole")[3:7] == ["1.0000", 1, 1, 1], "paired ratios")
    case["ns"]["X"][3][1] = True
    try:
        e.check_times(key, case, METHODS)
    except ValueError:
        pass
    else:
        raise AssertionError("accepted bool as nanoseconds")


if __name__ == "__main__":
    protocol()
    clock_boundary()
    first, second = profiles(1), profiles(2)
    t.need(all(a != b for a, b in zip(first, second, strict=True)), "alternate stream")
    print("Profiles, splits, work, schedule, synthetic clocks, exact choice and reporting passed.")
    print("Development input check", t.fingerprint([first, second]))
