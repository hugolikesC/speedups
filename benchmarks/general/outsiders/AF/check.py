"""Pass AF's trial.py as the first command-line argument."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

import workloads


def chain(payload):
    # Longest compatible chain ending at each box, in left-edge order.
    _, boxes, gaps = payload
    answers = []
    ordered = sorted(boxes)
    for gap in gaps:
        states = []
        for left, right, score in ordered:
            prior = max((v for end, v in states if end + gap <= left), default=0)
            states.append((right, score + prior))
        answers.append(max((v for _, v in states), default=0))
    return tuple(answers)


def exhaustive(payload):
    _, boxes, gaps = payload
    choices = []
    for mask in range(1 << len(boxes)):
        group = sorted(box for j, box in enumerate(boxes) if mask & (1 << j))
        slack = min((b[0] - a[1] for a, b in zip(group, group[1:])), default=2**64)
        choices.append((slack, sum(box[2] for box in group)))
    return tuple(max(score for slack, score in choices if slack >= g) for g in gaps)


def compare(target, payload, saved):
    assert type(payload) is tuple and len(payload) == 3
    tag, boxes, gaps = payload
    assert type(tag) is str and tag == "schedule"
    assert type(boxes) is type(gaps) is tuple
    assert all(type(g) is int and 0 <= g < 2**64 for g in gaps)
    for box in boxes:
        assert type(box) is tuple and len(box) == 3 and box[0] < box[1]
        assert all(type(v) is int and 0 <= v < 2**64 for v in box)
    assert len(repr(payload)) < 2**20
    want = chain(payload)
    if len(boxes) <= 10:
        assert want == exhaustive(payload)
    for solve in (workloads.special, target.direct, target.strong, target.optimized):
        reply = solve(payload)
        assert type(reply) is tuple and all(type(x) is int for x in reply)
        assert reply == want, (solve.__name__, payload, want, reply)
        saved.append((reply, want))
    return want


def main(path):
    spec = spec_from_file_location("reviewed", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    names = workloads.label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    saved, previous = [], {}
    for seed in (1, 2):
        jobs = workloads.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for key, payload in jobs.items():
            assert payload != previous.get(key)
            previous[key] = payload
            answers = compare(target, payload, saved)
            print(seed, key, "boxes, requests, distinct gaps, distinct scores",
                  len(payload[1]), len(answers), len(set(payload[2])), len(set(answers)))
        assert jobs == workloads.cases(seed)

    maximum = 2**64 - 1
    for boxes, gaps in (
        ((), ()), ((), (1, 0, 1)), (((2, 4, 1),), ()),
        (((3, 6, 1), (0, 3, 1), (6, 7, 1)), (1, 0, 1, 9)),
        (((0, 8, 9), (0, 3, 5), (4, 8, 6)), (1, 2, 0, 1)),
        (((0, 3, 0), (3, 4, 0)), (0, 2)),
        (((3, 5, 7), (1, 5, 7), (3, 5, 7), (6, 9, 7)), (2, 1, 0)),
        (((0, 1, 2), (maximum-1, maximum, 3)), (maximum, maximum-2, 0)),
        (tuple((4*i, 4*i+2, 1+i % 3) for i in range(18)), tuple(range(40, -1, -1))),
    ):
        compare(target, ("schedule", boxes, gaps), saved)
    assert all(reply == want for reply, want in saved)
    print("Full ordered answers, strict types and saved replies passed.")


if __name__ == "__main__":
    main(argv[1])
