"""Run python3 -B check.py /path/to/trial.py on the reviewed target."""

import importlib.util
import sys

from workloads import cases, label, special


def reference(payload):
    kind, sources, queries = payload
    answers = []
    for k, a, b in queries:
        block = sources[k][a:b]
        if kind == "energy":
            answers.append(sum(value**2 for value in block))
        elif kind == "sales":
            answers.append(sum(n*p for n, p, _ in block) - sum(c for _, _, c in block))
        else:
            answers.append(sum(value == 10 for value in block))
    return tuple(answers)


def layout(payload, overview):
    kind, planes, queries = payload
    assert kind == "energy" and len(repr(payload)) < 2**20
    assert type(planes) is tuple and len(planes) == 3
    for plane, limit in zip(planes, (4, 2, 4)):
        assert type(plane) is tuple and len(plane) == 4096
        assert all(type(x) is int and abs(x) <= limit for x in plane)
    assert type(queries) is tuple
    assert all(type(q) is tuple and all(type(x) is int for x in q) for q in queries)

    # Decode each tile's origin by descending the four quadrants.
    def origin(start):
        x = y = 0
        for side in (32, 16, 8, 4, 2, 1):
            quadrant, start = divmod(start, side*side)
            x += side * (quadrant % 2)
            y += side * (quadrant // 2)
        return x, y

    pos = 0
    levels = ((64, 64), (64, 32), (64, 16), (32, 8)) if overview else ((64, 8),)
    for side, size in levels:
        left, top = origin(queries[pos][1])
        assert left % side == top % side == 0
        assert 0 <= left <= 64-side and 0 <= top <= 64-side
        for y in range(top, top+side, size):
            for x in range(left, left+side, size):
                a = queries[pos][1]
                assert a % (size*size) == 0 and origin(a) == (x, y)
                for channel in range(3):
                    assert queries[pos] == (channel, a, a+size*size)
                    pos += 1
    assert pos == len(queries)


def edges():
    yield "energy", (), ()
    yield "energy", ((),), ((0, 0, 0),)
    seq = tuple(range(-64, 65))
    yield "energy", (seq,), ((0, 72, 72), (0, 1, 32), (0, 32, 64), (0, 96, 129))
    yield "energy", (seq,), ((0, 0, 129), (0, 1, 125), (0, 3, 129),
                              (0, 0, 127), (0, 0, 127), (0, 129, 129))
    planes = tuple((i-17, i+7) * 40 for i in range(33))
    yield "energy", planes, tuple((k, 4, 75) for k in (0, 32, 0, 32, 32, 0, 1))
    rows = ((1, 10, 500), (3, 50, 1), (2, 10, 20)) * 45
    yield "sales", (rows,), ((0, 0, 1), (0, 0, 135), (0, 4, 90), (0, 1, 134))
    text = b"x"*511 + b"\n\n" + b"\x00"*510 + b"\n"
    yield "breaks", (text,), ((0, 0, 1024), (0, 511, 513), (0, 512, 1024),
                              (0, 0, 1024), (0, 512, 512))


def main(path):
    spec = importlib.util.spec_from_file_location("reviewed_trial", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    methods = (special, target.direct, target.strong, target.optimized)
    descriptions = label()
    assert type(descriptions) is tuple and len(descriptions) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in descriptions)
    jobs = []
    for seed in (1, 2):
        group = cases(seed)
        assert type(group) is dict and tuple(group) == ("ordinary", "adverse")
        assert group == cases(seed)
        for name, job in group.items():
            layout(job, name == "ordinary")
            jobs.append(job)
    assert jobs[0][1] != jobs[2][1] and jobs[1][1] != jobs[3][1]
    jobs.extend(edges())
    saved = []
    for job in jobs:
        expected = reference(job)
        for method in methods:
            result = method(job)
            assert type(result) is tuple and all(type(x) is int for x in result)
            assert result == expected
            saved.append((result, expected))
    assert all(result == expected for result, expected in saved)
    print("OK")


if __name__ == "__main__":
    main(sys.argv[1])
