"""Check certificates, exceptions, unsupported functions and very large steps."""
from math import comb
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import examples
import skip


def direct(fn, state, n):
    for _ in range(n):
        state = fn(*state)
    return state


def report(fn, state, n, expected):
    record = skip.step_report(fn, state, n)
    assert record["state"] == expected, (fn.__name__, state, n, record, expected)
    assert len(record["state"]) == len(state) and all(type(x) is int for x in record["state"])
    assert record["ordinary"] + record["skipped"] == n
    elapsed = skipped = 0
    for start, size, blocks in record["jumps"]:
        assert start >= elapsed and min(size, blocks) >= 1
        elapsed = start + size*blocks
        skipped += size*blocks
    assert elapsed <= n and skipped == record["skipped"]
    return record


def rejects(kind, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except kind:
        return
    raise AssertionError((kind, fn, args))


def algebra():
    rng = Random(244007)
    at = skip._at
    for _ in range(2500):
        a, b = (skip._trim([rng.randint(-200, 200) for _ in range(rng.randint(1, 5))])
                for _ in range(2))
        bound = rng.randrange(2, 200)
        p = skip._Proof(bound)
        v, w = skip._poly(p, a), skip._poly(p, b)
        try:
            divided = skip._division(p, v, w)
        except skip._Decline:
            divided = None
        for t in (0, 1, 2, 12, 100, 10**15):
            x = sum(c*comb(t, i) for i, c in enumerate(a))
            y = sum(c*comb(t, i) for i, c in enumerate(b))
            assert at(a, t) == x and at(b, t) == y
            assert at(skip._coeff(v+w), t) == x+y
            assert at(skip._coeff(v-w), t) == x-y
            assert at(skip._coeff(v*w), t) == x*y
            assert at(skip._shift(a), t) == at(a, t+1)
        if divided is not None:
            for t in range(p.blocks):
                x, y = at(a, t), at(b, t)
                assert tuple(at(skip._coeff(k), t) for k in divided) == divmod(x, y)
        history = [(at(a, i), at(b, i)) for i in range(36)]
        for jump in (1, 2, 3, 5, 7):
            x, y = skip._fit(history, jump)
            for n in (0, 1, 19, 10**9):
                assert (at(x, n), at(y, n)) == (at(a, 35+jump*n), at(b, 35+jump*n))
        for rule in (lambda x, y: x < y, lambda x, y: x >= y, lambda x, y: x > y,
                     lambda x, y: x <= y, lambda x, y: x == y, lambda x, y: x != y):
            p = skip._Proof(bound)
            try:
                result = rule(skip._poly(p, a), skip._poly(p, b))
            except skip._Decline:
                continue
            assert all(rule(at(a, t), at(b, t)) is result for t in range(p.blocks))
    print("2,500 polynomial pairs, signed division, comparisons and shifted fits")


def small():
    sizes = (0, 1, 3, 8, 127, 255, 256, 257, 383, 384, 385, 1023, 4096, 10000,
             50000, 50004, 100193)
    saved = 0
    for fn, state in examples.CASES:
        assert skip._eligible(fn, len(state)), fn.__name__
        expected = state
        before = 0
        for n in sizes:
            expected = direct(fn, expected, n-before)
            before = n
            result = report(fn, state, n, expected)
            if n == sizes[-1]:
                saved += result["skipped"] > 0
            if n <= 4096:
                assert skip.run_steps(fn, state, n) == expected
            if n < skip._START:
                assert not result["jumps"] and not result["probes"]
    assert len(examples.CASES) == 24 and saved >= 21
    print(len(sizes)*len(examples.CASES), "development comparisons with", saved,
          "skipping some work on the longest input")


def large():
    n = 10**15
    cases = [
        (examples.top, (0, 0, 0, 0, 0), (n, n, comb(n, 2), comb(n, 3), comb(n, 4))),
        (examples.drift, (-2, 8), (-2+n, 8-2*n+comb(n, 2))),
        (examples.identity, (12, 5), (n+12, 5+n*10)),
        (examples.cycle, (0, 7), (10+(n-10) % 11, 7)),
        (examples.counter, (0, 10), (n, 10+2*n-102)),
        (examples.hidden, (0, 0, 57890123456), (n, 2*n+1196, 57890123456)),
        (examples.oscillate, (3, 0, 0), (3, 3*(n//2), 3*(n//2)*(n//2+1))),
    ]
    for k in (0, 5, 6, 7, n//2, n-1, n, n+1):
        m = min(k, n)
        expected = m*(m-1)*(2*m-1)//6
        if k < n:
            expected += (n*(n-1)-k*(k+1))//2-13
        cases.append((examples.bands, (0, k, 0), (n, k, expected)))
    for fn, state, expected in cases:
        assert skip.run_steps(fn, state, n, limit=10000) == expected, fn.__name__
    print(len(cases), "independent answers at one quadrillion ticks")


def fallback():
    for ticks in (256, 257, 336, 512, 513):
        ring = report(examples.ring, (1,), ticks, (pow(3, ticks, 257),))
        assert all(count for _, _, count in ring["jumps"])
    n = 1000001
    count = skip.step_report(examples.saw, (0, 0), n)["ordinary"]
    assert count < 100
    q, r = divmod(n, 7)
    expected = (r, q*(12-6*23)-r*23)
    for budget in range(128):
        if budget < count:
            rejects(skip.StepLimit, skip.run_steps, examples.saw, (0, 0), n, limit=budget)
        else:
            assert skip.run_steps(examples.saw, (0, 0), n, limit=budget) == expected
    seen = []
    def noisy(n):
        seen.append(n)
        return n+1,
    result = report(noisy, (2,), 1024, (1026,))
    assert not result["skipped"] and seen == list(range(2, 1026))
    rejects(skip.StepLimit, skip.run_steps, noisy, (1,), 10**15, limit=500)
    assert seen == list(range(2, 1026))
    rejects(skip.StepLimit, skip.run_steps, examples.declining, (0, 6, 2), 100000, limit=100)
    rejects(ZeroDivisionError, skip.run_steps, examples.drop, (0, 0), 50038)
    assert skip.run_steps(examples.drop, (0, 0), 50037) == direct(examples.drop, (0, 0), 50037)
    rejects(TypeError, skip.run_steps, examples.drop, (0,), 300)
    rejects(ValueError, skip.run_steps, noisy, (0,), 1, limit=False)
    for value in (True, -1, 10**15+1, 2.5):
        rejects(ValueError, skip.run_steps, noisy, (0,), value)
    with TemporaryDirectory() as folder:
        f = Path(folder) / "different.py"
        program = "def step(a):\n    return a+2,\n"
        mod = {}
        exec(compile(program, str(f), "exec"), mod)
        step = mod["step"]
        f.write_text(program, encoding="utf-8")
        assert skip._eligible(step, 1)
        for source in (program.replace("+2", "+3"), program.replace("+2", "+2.0"),
                       "def step(a):\n    return -a,\n", "bad source.\n"):
            f.write_text(source, encoding="utf-8")
            assert not skip._eligible(step, 1)
            assert not report(step, (0,), 1000, (2000,))["skipped"]
        f.unlink()
        assert not skip._eligible(step, 1)
    print("Fallback effects, error timing, work limits, changed and missing source")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("keep assertions enabled")
    algebra()
    small()
    large()
    fallback()
