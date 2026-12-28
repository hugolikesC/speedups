"""Pass the path of the reviewed trial.py as the sole argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from competitor import competitor


def scalar(tag, row):
    if tag == "page":
        used = -1
        count = 1
        for word in row:
            used += 1 + word
            if used > 24:
                count += 1
                used = word
        return count
    if tag == "dispatch":
        now = 0
        for start, length, deadline in row:
            now = max(start, now) + length
            if now > deadline:
                return 0
        return 1
    assert tag == "sensor"
    return int(sum(abs(x-y) for x, y in zip(row, row[1:])) >= 80 * (len(row) - 1))


def oracle(payload):
    tag, initial, frames = payload
    state = list(initial)
    answers = []
    for edits, threshold in frames:
        for index, replacement in edits:
            state[index] = replacement
        answers.append(sum(scalar(tag, row) for row in state) >= threshold)
    return tuple(answers)


def stress(seed):
    rng = Random(seed)

    def pick(limit):
        return int(rng.random() * limit)

    large = 1 << 180
    pools = (
        ("page", ((1,), (24,), (12, 11), (12, 12), (1,) * 8, (24,) * 8, (10, 1, 12, 2))),
        ("dispatch", ((), ((-3, 1, 0),), ((0, 1, 1),), ((9, 2, 11), (9, 6, 16)),
                      ((large, 2, large + 2), (1, 3, large + 5)))),
        ("sensor", (bytes((1, 80)), bytes((80, 0)), bytes((255, 0, 254)),
                    bytes(range(255)), bytes((0, 40, 160)), bytes((0, 40, 159)))),
    )
    for tag, rows in pools:
        for n in (0, 1, 2, 7, 34):
            initial = tuple(rows[pick(len(rows))] for _ in range(n))
            yield tag, initial, ()
            frames = []
            limit = n * (8 if tag == "page" else 1)
            for j in range(42):
                # Include complete, unsorted, partial and repeated overwrites.
                if not n:
                    indices = ()
                elif j % 6 == 0:
                    indices = tuple(reversed(range(n))) + (0,)
                elif j % 6 == 1:
                    indices = (0,) * (n + 2)
                else:
                    indices = tuple(pick(n) for _ in range(pick(n + 1)))
                edits = tuple((i, rows[pick(len(rows))]) for i in indices)
                t = (-large, 0, 1, limit // 2, limit, limit + 1, large)[j % 7]
                frames.append((edits, t))
                frames.append(((), pick(limit + 2)))
            yield tag, initial, tuple(frames)
            # After refreshing every slot, probe the exact threshold repeatedly.
            edits = tuple((i, rows[i % len(rows)]) for i in reversed(range(n)))
            total = sum(scalar(tag, row) for _, row in edits)
            yield tag, initial, ((edits, total), ((), total + 1), ((), total))


def contrasts():
    n = 80
    schedules = (((0, 1, 1),),) * n
    yield "dispatch", schedules, (((), 1),)
    writes = tuple((0, ((i, 1, i + 1),)) for i in range(n))
    yield "dispatch", schedules, (((), n),) + ((writes, n),) * 40


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    jobs = list(contrasts())
    for seed in (1, 2):
        examples = target.cases(seed)
        assert tuple(examples) == ("first", "second", "third", "adverse")
        jobs.extend(examples.values())
        jobs.extend(stress(seed))
    for job in jobs:
        expected = oracle(job)
        for method in (competitor, target.direct, target.strong, target.optimized):
            got = method(job)
            assert type(got) is tuple and all(type(x) is bool for x in got)
            assert got == expected, (method.__name__, job[0])
        saved.append((job, competitor(job), expected))
    for job, reply, expected in reversed(saved):
        assert reply == expected == competitor(job)
    print(len(saved), "jobs passed,", sum(len(x[2]) for x in saved), "ordered answers per method")


if __name__ == "__main__":
    main(sys.argv[1])
