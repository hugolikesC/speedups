"""Validate native formulas against independent exact Python reference methods."""
from argparse import ArgumentParser
import json
from pathlib import Path
from random import Random
from subprocess import PIPE, run
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from reference import model, reference

NAMES = model.NAMES
LENGTHS = (8, 9, 10, 11, 12, 13, 17, 23, 31, 39, 64, 79, 101, 137, 201, 337,
           512, 1305, 4096, 7157, 32767, 65536, 100001, 199999, 200000)


def material(team, app, expert, seed, length, direct=False):
    n, expr = app.generate(seed, length)
    assert n == length
    want = reference(n, expr)
    specialized = expert.solve(n, expr)
    assert type(specialized) is int and specialized == want, (team, n, seed, specialized, want)
    if direct and n <= 512:
        loop = app.direct(n, expr)
        assert type(loop) is int and loop == want, (team, n, seed, loop, want)
    return json.dumps([n, expr], separators=(",", ":")).encode("ascii"), str(want).encode("ascii")


def trial():
    for family, base in (("Earlier", 430371), ("Another", 1278901)):
        for length in (8, 200000):
            for i, team in enumerate(NAMES):
                seed = base + i
                app = model.load("applications", team)
                expert = model.load("specialists", team)
                data, want = material(team, app, expert, seed, length)
                yield (family, team, seed, length), data, want


def check(binary):
    count = 0
    for i, team in enumerate(NAMES):
        app = model.load("applications", team)
        expert = model.load("specialists", team)
        rng = Random(512016 + i)
        cases = [(n, seed) for n in LENGTHS for seed in range(24)]
        cases.extend((rng.randrange(8, 200001), rng.randrange(2**40)) for _ in range(400))
        lines, answers = [], []
        for n, seed in cases:
            data, want = material(team, app, expert, seed, n, direct=True)
            lines.append(team.encode("ascii") + b"\t" + data + b"\n")
            answers.append(want)
        result = run([str(binary), "check"], input=b"".join(lines), stdout=PIPE, stderr=PIPE, timeout=60)
        assert result.returncode == 0 and not result.stderr, (team, result.stderr)
        actual = result.stdout.splitlines()
        assert len(actual) == len(answers) == 1000
        for case, got, want in zip(cases, actual, answers):
            assert got == want, (team, case, got, want)
        count += len(actual)
        print(team, "passed", len(answers), flush=True)
    assert count == 24000
    print("Verified", count, "specialist answers")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    check(p.parse_args().binary.resolve(strict=True))
