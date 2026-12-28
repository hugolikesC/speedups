"""Compare all ordered answers with the inspected trial and simple oracles."""

import importlib.util
import sys
from random import Random

from competitor import competitor


def exact(value, expected):
    assert type(value) is type(expected)
    if type(expected) is tuple:
        assert len(value) == len(expected)
        for item, want in zip(value, expected):
            exact(item, want)
    else:
        assert value == expected, (value, expected)


def scan(kind, part):
    if not part:
        return None
    if kind == 0:
        ends = [0, 100]
        for delta in part:
            ends = [max(0, min(100, v + delta)) for v in ends]
        return sum(part), ends[0], ends[1]
    if kind == 1:
        sums = [0]
        for x in part:
            sums.append(sums[-1] + x)
        best = max(s - min(sums[:i + 1]) for i, s in enumerate(sums))
        return sums[-1], max(sums), sums[-1] - min(sums), best
    result = []
    for lane in (0, 1):
        u, v = part[0][2*lane:2*lane + 2]
        for a, b, c, d in part[1:]:
            u, v = min(u + a, v + c), min(u + b, v + d)
        result.extend((u, v))
    return tuple(result)


def reference(job):
    kind, items, events = job
    work = list(items)
    result = []
    for edit, start, end in events:
        if edit:
            work[start] = end
        else:
            result.append(scan(kind, work[start:end]))
    return tuple(result)


def edges():
    for kind in range(3):
        yield kind, (), ((0, 0, 0),)
        if kind == 2:
            items = tuple((i % 7, 1 + i % 9, 15 - i % 8, i % 4) for i in range(192))
        else:
            items = (190, -4, -101, 44, 0, 9, -5, -170, 3, 101, -1, 0) * 16
        yield kind, items[:128], ((0, 0, 64), (0, 64, 128)) * 12
        yield kind, items, ((0, 0, 64), (0, 64, 128), (0, 128, 192)) * 6
        events = [(0, 2, 16), (0, 0, 9), (0, 9, 20), (0, 30, 54)]
        for i in (0, 8, 9, 12, 41, 42, 48, 191, 9):
            events.extend(((1, i, items[(i + 5) % len(items)]),
                           (0, 0, 25), (0, 27, 66), (0, 0, 25), (0, i, i + 1)))
        yield kind, items, tuple(events)
        yield kind, items[:19], tuple((0, i, j) for i in range(20) for j in range(i, 20))


def varied(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    for kind in range(3):
        def raw():
            if kind == 2:
                return tuple(pick(31) - 7 for _ in range(4))
            return pick(401) - 200 if pick(4) == 0 else pick(41) - 20

        for n in (1, 7, 8, 9, 10, 23, 63, 96):
            items = tuple(raw() for _ in range(n))
            events = []
            for _ in range(100):
                if pick(4) == 0:
                    i = pick(n)
                    events.append((1, i, raw() if pick(3) else items[i]))
                else:
                    a, b = sorted((pick(n + 1), pick(n + 1)))
                    events.append((0, a, b))
            yield kind, items, tuple(events)


def main(path):
    spec = importlib.util.spec_from_file_location("reviewed_trial", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    held = []
    jobs = replies = 0

    def verify(job):
        nonlocal jobs, replies
        expected = reference(job)
        for method in (target.direct, target.strong, target.optimized, competitor):
            actual = method(job)
            exact(actual, expected)
        held.append((actual, expected))
        jobs += 1
        replies += len(expected)

    for seed in (1, 2):
        examples = target.cases(seed)
        assert tuple(examples) == ("first", "second", "third", "adverse")
        for job in examples.values():
            verify(job)
        for job in varied(seed):
            verify(job)
    for job in edges():
        verify(job)
    for answer, expected in held:
        exact(answer, expected)
    print(jobs, "jobs,", replies, "ordered replies per method. Exact types passed.")


if __name__ == "__main__":
    main(sys.argv[1])
