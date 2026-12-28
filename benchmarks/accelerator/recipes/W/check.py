"""Check the full queue against a stage-first allocation of rehearsal slots."""

from collections import Counter
import re

import example
from speedups.accelerator import Accelerator


def independent(payload):
    plan, frames = payload
    answers = []
    for stage, studio in frames:
        rooms = [Counter(book.decode("ascii")) for book in (stage, studio)]
        rows = []
        for pos, (code, target, minimum) in enumerate(plan):
            used = [room[code] + room[code.lower()] // 2 for room in rooms]
            onsite = max(0, -((used[0] - minimum) // 15))
            remaining = target - sum(used) - 15 * onsite
            extra = max(0, -(-remaining // 15))
            if onsite or extra:
                rows.append((-(onsite + extra), pos, code, onsite))
        rows.sort()
        answers.append(tuple((code, -neg, onsite)
                             for neg, _, code, onsite in rows[:4]))
    return tuple(answers)


def verify(answer, expected):
    assert type(answer) is tuple and answer == expected
    assert len(repr(answer).encode("ascii")) < 2**20
    for reply in answer:
        assert type(reply) is tuple and len(reply) <= 4
        for row in reply:
            assert type(row) is tuple and len(row) == 3
            code, total, onsite = row
            assert type(code) is str and type(total) is type(onsite) is int
            assert total > 0 and 0 <= onsite <= total


def exercise(payload, expected):
    saved = repr(payload)
    verify(example.direct(payload), expected)
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        verify(example.integrated(engine, payload), expected)
    assert repr(payload) == saved


def hand_check():
    plan = (("C", 32, 5), ("E", 45, 16), ("A", 45, 30),
            ("D", 31, 0), ("B", 30, 15), ("F", 45, 20))
    stage = b"A" * 14 + b"a" + b"B" * 15 + b"C" * 5 + b"F" * 20 + b"a"
    studio = b"A" * 30 + b"B" * 15 + b"C" * 12 + b"E" * 45 + b"F" * 10
    covered = b"".join(code.encode("ascii") * target for code, target, _ in plan)
    frames = ((stage, studio), (stage[:-1], studio + b"D" * 31),
              (stage[::-1], studio[::-1]), (covered, b""), (b"", b""))
    first = (("D", 3, 0), ("E", 2, 2), ("C", 1, 0), ("A", 1, 1))
    second = (("E", 2, 2), ("A", 2, 2), ("C", 1, 0), ("F", 1, 0))
    empty = (("C", 3, 1), ("E", 3, 2), ("A", 3, 2), ("D", 3, 0))
    expected = (first, second, first, (), empty)
    assert independent((plan, frames)) == expected
    exercise((plan, frames), expected)

    for diary in (stage, studio, b"", b".aa.BbCc"):
        whole = example._scan(diary)
        for cut in range(len(diary) + 1):
            left, right = example._scan(diary[:cut]), example._scan(diary[cut:])
            assert example._merge(left, right) == whole


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    assert len(repr(payload).encode("ascii")) < 2**21
    plan, frames = payload
    assert type(plan) is tuple and 4 <= len(plan) <= 16
    assert len({job[0] for job in plan}) == len(plan)
    for job in plan:
        assert type(job) is tuple and len(job) == 3
        code, target, minimum = job
        assert type(code) is str and re.fullmatch("[A-P]", code)
        assert type(target) is type(minimum) is int and 0 <= minimum <= target
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    size = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        for book in frame:
            assert type(book) is bytes and re.fullmatch(rb"[A-Pa-p.]*", book)
            size += len(book)
    assert 40 * 1024 <= size <= 300 * 1024


def main():
    label = example.label()
    assert type(label) is str and re.fullmatch("[A-Za-z0-9 -]{1,70}", label)
    hand_check()
    earlier = None
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed)
        assert cases["local"] != cases["turnover"]
        for kind, payload in cases.items():
            validate(payload)
            if earlier is not None:
                assert payload != earlier[kind]
            expected = independent(payload)
            assert len(set(expected)) > 1
            exercise(payload, expected)
        earlier = cases


if __name__ == "__main__":
    main()
