"""Check a trusted trial.py and the independent implementation side by side."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
from random import Random
import sys

from competitor import competitor


def reference(job):
    """Literal scalar semantics for each rule, with an independent table per rule."""
    kind, source, program, edits = job

    def build(cmd):
        if kind == "keys":
            a, b = cmd
            return bytes(b if v == a else a if v == b else v for v in range(256))
        if kind == "stock":
            return bytes(min(255, max(0, v+cmd)) for v in range(256))
        a, b = cmd
        return bytes(v ^ (1 << b) if v & (1 << a) else v for v in range(256))

    maps = list(map(build, program))

    def render():
        data = source
        for table in maps:
            data = data.translate(table)
        return data

    answers = [render()]
    for i, cmd in edits:
        maps[i] = build(cmd)
        answers.append(render())
    return tuple(answers)


def verify(module, job, prefixes=False):
    expected = reference(job)
    assert len(expected) == len(job[3])+1
    held = []
    for method in (competitor, module.direct, module.strong, module.optimized):
        got = method(job)
        assert type(got) is tuple and all(type(x) is bytes for x in got)
        assert got == expected, (method.__name__, job[0], len(job[1]), len(job[2]))
        held.append(got)
        if prefixes:
            for n in (0, 1, len(job[3])//2):
                assert method(job[:3]+(job[3][:n],)) == expected[:n+1]
    assert all(answer == expected for answer in held)
    return len(expected)


def controls(module):
    alphabet = bytes(range(256))
    jobs = []
    for kind, commands in (
        ("keys", (b"AA", b"AB", b"BA", b"AC")),
        ("stock", (-255, -1, 0, 1, 255)),
        ("layers", ((0, 0), (0, 7), (7, 0), (7, 7))),
    ):
        jobs.append((kind, alphabet, (), ()))
        jobs.append((kind, b"", commands, ((0, commands[-1]),)))
        for program in product(commands, repeat=3):
            edits = tuple((i, new) for i in (0, 2, 1) for new in commands)
            jobs.append((kind, b"\0ABC\x80\xfe\xff", program, edits))
    # All signed shifts, every bit pair including clears, all possible source bytes.
    jobs.append(("stock", alphabet, (0,), tuple((0, d) for d in range(-255, 256))))
    bits = tuple(product(range(8), repeat=2))
    for data in (alphabet, alphabet+b"\0"):
        jobs.append(("layers", data, bits, tuple((63-i, op) for i, op in enumerate(bits))))
        jobs.append(("stock", data, (1, 2, 255, 2, -255, -1),
                     ((0, -5), (2, 0), (4, 0), (1, 3), (5, 0), (2, -255), (0, 9))))
        jobs.append(("keys", data, (b"AB", b"CA", b"DA", b"DD", b"XY"),
                     ((4, b"YZ"), (0, b"AC"), (4, b"ZY"), (3, b"\0\xff"), (1, b"CB"))))
    snapshots = sum(verify(module, job) for job in jobs)
    print(len(jobs), "edge jobs and", snapshots, "snapshots passed")


def varied(module, seed):
    r = Random(seed)
    snapshots = 0
    for kind, draw in (
        ("keys", lambda: bytes((r.randrange(256), r.randrange(256)))),
        ("stock", lambda: r.randrange(-255, 256)),
        ("layers", lambda: (r.randrange(8), r.randrange(8))),
    ):
        for n, size in ((1, 1), (2, 30), (3, 0), (7, 79), (14, 255),
                        (31, 256), (63, 257), (65, 700), (127, 1025)):
            source = bytes(r.randrange(256) for _ in range(size))
            program = tuple(draw() for _ in range(n))
            ops = list(program)
            edits = []
            for j in range(36):
                i = (0, n-1, r.randrange(n), n//2)[j % 4]
                new = ops[i] if j % 7 == 0 else draw()
                ops[i] = new
                edits.append((i, new))
            snapshots += verify(module, (kind, source, program, tuple(edits)))
    # Small opposing deltas preserve unsaturated interiors. Distinct bit
    # indices here keep long layer chains invertible.
    for kind, draw in (
        ("keys", lambda: bytes((r.randrange(10), r.randrange(10)))),
        ("stock", lambda: r.randrange(-6, 7)),
        ("layers", lambda: tuple(r.sample(range(8), 2))),
    ):
        for n in (23, 56, 101):
            source = bytes(range(256)) + bytes(r.randrange(256) for _ in range(n))
            ops = tuple(draw() for _ in range(n))
            edits = tuple((r.randrange(n), draw()) for _ in range(72))
            snapshots += verify(module, (kind, source, ops, edits))
    print("seed", seed, "varied snapshots", snapshots)


def work(job):
    """Logical counts for the short, effective edits used in the printed cases."""
    kind, source, program, edits = job
    n, m = len(program), len(source)
    assert n > 0 and m <= 256
    height = (n-1).bit_length()
    build = (1 << height)-1
    cursor = left = travel = advances = 0
    right = n-1
    split = (n+1)//2
    tree = False
    # The reviewed cursor starts with n-1 suffix translations and two data passes.
    reviewed = (n-1)*256 + 2*m
    ops = list(program)
    for i, new in edits:
        assert ops[i] != new
        if kind == "keys":
            assert set(ops[i]) != set(new) and len(set(new)) == 2
        ops[i] = new
        d = abs(i-cursor)
        if tree:
            reviewed += height*256 + m
        elif d > 2*height:
            tree = True
            reviewed += build*256 + m
        else:
            reviewed += d*(m if i > cursor else 256) + 2*m
        if kind == "keys":
            if i < split:
                if left-i > n.bit_length():
                    split = (i+left+1)//2
                travel += abs(i-left)
                left = i
            else:
                if i-right > n.bit_length():
                    split = (right+i+1)//2
                travel += abs(i-right)
                right = i
            assert left < split <= right
        else:
            travel += d
            advances += max(0, i-cursor)
        cursor = i
    versions = len(edits)+1
    strong = (build + height*len(edits))*256 + versions*m
    ours = (versions+advances)*m if kind != "layers" else 0
    return versions*m, strong, reviewed, ours, travel


def main(path):
    # The path must refer to the already inspected source supplied for review.
    spec = spec_from_file_location("reviewed_trial", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    print("Counts of output bytes, input bytes to translate, and cursor steps")
    print("seed case           output      tree   reviewed   competitor      steps")
    for seed in (1, 2):
        jobs = module.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for name, job in jobs.items():
            verify(module, job, prefixes=True)
            if job[0] == "stock":
                out = competitor(job)
                assert all(x != y for x, y in zip(out, out[1:]))
            size, tree, reviewed, ours, steps = work(job)
            print(f"{seed:4} {name:8} {size:12} {tree:9} {reviewed:10} {ours:12} {steps:10}")
    controls(module)
    for seed in (1, 2):
        varied(module, seed)
    script = (b"AB",) * 256
    edits = tuple((127*(j % 2), b"AC" if j % 4 < 2 else b"AB") for j in range(64))
    jump = ("keys", b"ABCD"*16, script, edits)
    verify(module, jump)
    assert work(jump)[-1] == 127+127+128
    print("two sites originally in one half", work(jump))
    edits = tuple(((0, 127, 255)[j % 3], b"AC" if j % 6 < 3 else b"AB")
                  for j in range(66))
    cycle = ("keys", b"ABCD"*16, script, edits)
    verify(module, cycle)
    assert work(cycle)[-1] > 5000
    print("three-site counterexample", work(cycle))


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B check.py PATH_TO_REVIEWED_TRIAL_PY")
    main(Path(sys.argv[1]))
