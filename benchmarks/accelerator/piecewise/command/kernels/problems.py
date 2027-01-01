"""Common inputs, exact cross-checks and generated stress cases for the arithmetic study."""
from argparse import ArgumentParser
import json
from pathlib import Path
from random import Random
from subprocess import PIPE, run
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from reference import inputs, model, read, reference

METHODS = ["Original", *model.NAMES]
SIZES = (8, 200000, 10**15)


def study(group):
    assert group in ("initial", "transfer")
    for n in SIZES:
        for i, team in enumerate(model.NAMES):
            app = model.load("applications", team) if group == "initial" else read(HERE / "transfer" / team / "workload.py")
            seed = (701103 if group == "initial" else 530977) + i
            k, e = app.generate(seed, n)
            assert n == k and (k, e) == app.generate(seed, n)
            yield (group, team, n, seed), e, reference(n, e)


def assorted():
    rng = Random(700807)
    for i in range(3456):
        n = (0, 1, 2, 3, 8, 47, 79, 200000, 10**9, 10**15, 10**15-1, 10**15-2)[i % 12]
        limit = 10**30
        def leaf(deg):
            if deg and rng.randrange(2):
                return "x"
            return rng.choice([0, -1, 1, -10**6, 10**6, rng.randrange(-10**6, 10**6)])
        def expr(depth, degree):
            if depth == 0 or rng.randrange(12) == 0:
                return leaf(degree)
            mode = rng.randrange(9)
            if mode < 3:
                split = rng.randint(0, degree)
                return ("*", expr(depth - 1, split), expr(depth - 1, degree - split))
            left, right = expr(depth - 1, degree), expr(depth - 1, degree)
            if mode < 5:
                return ("+" if mode == 3 else "-", left, right)
            start = rng.choice([0, 1, max(0, n - 1), rng.randint(0, n)])
            end = rng.choice([start, min(n, start + 1), rng.randint(0, n), 0, n])
            a = rng.choice((-1, 1))
            b, c = -a * (start + end), a * start * end
            if mode == 6:
                a, b, c = 0, a, -a * start
            elif mode == 7:
                b += rng.choice((-1, 1))
                c = min(limit, max(-limit, c + rng.randint(-3, 3)))
            elif mode == 8:
                a, b, c = (rng.choice((0, -limit, limit, rng.randint(-limit, limit))) for _ in range(3))
            return ("if", rng.choice(model.OPS), a, b, c, left, right)
        e = expr(2 + (i // 12) % 4, 8)
        want = reference(n, e)
        if n <= 79:
            assert want == sum(model.value(e, x) for x in range(n))
        yield n, e, want


def challenge():
    for team in model.NAMES:
        rows = read(HERE / "stress" / team / "stress.py").cases()
        assert len(rows) == len({r[0] for r in rows}) == 4
        for index, (label, n, e) in enumerate(rows):
            lo, hi = ((1, 64), (65, 200000), (10**12, 10**15), (10**12, 10**15))[index]
            assert lo <= n <= hi, (team, label)
            yield n, e, reference(n, e)


def applications():
    for team in model.NAMES:
        module = read(HERE / "transfer" / team / "workload.py")
        for seed in (0, 1, 771450, 2**32 + 1):
            for n in (8, 39, 131, 1024, 200000, 10**15):
                size, e = module.generate(seed, n)
                assert size == n
                want = reference(n, e)
                if n <= 200000:
                    check = module.direct(n, e)
                    assert type(check) is int and check == want, (team, seed, n, check, want)
                yield n, e, want
    for group in ("initial", "transfer"):
        for (_, team, n, _), e, answer in study(group):
            if group == "transfer" and n <= 200000:
                app = read(HERE / "transfer" / team / "workload.py")
                assert app.direct(n, e) == answer
            yield n, e, answer


def check(binary, batches):
    total = 0
    for tag, factory, expected in batches:
        payload = []
        for i, (n, e, want) in enumerate(factory()):
            job = dict(Label=f"{tag}/{i}", Problem=[n, e], Want=str(want))
            payload.append(json.dumps(job, separators=(",", ":")).encode("ascii") + b"\n")
        assert len(payload) == expected
        result = run([str(binary), "check"], input=b"".join(payload), stdout=PIPE, timeout=180)
        result.check_returncode()
        assert list(map(json.loads, result.stdout.splitlines())) == [METHODS, expected]
        total += expected
        print(tag, expected, "passed", flush=True)
    print("Checked", total, "problems across", len(METHODS), "methods")


BATCHES = [("earlier", inputs, 1296), ("varied", assorted, 3456), ("manual", challenge, 96),
           ("applications", applications, 720)]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--group", choices=[t for t, _, _ in BATCHES])
    a = parser.parse_args()
    check(a.binary.resolve(strict=True), [b for b in BATCHES if not a.group or b[0] == a.group])
