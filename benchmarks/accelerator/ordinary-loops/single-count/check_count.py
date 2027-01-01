"""Keep exact answers, fallback effects and the choices on large inputs."""
from collections import Counter
from functools import partial
from hashlib import sha256
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cohort import BASE, NAMES, readers, sample
from check_series import capture


def plain(rate, n):
    total = 0
    for i in range(n):
        total += rate*i
    return total


def prior(rate, n):
    state = rate
    total = 0
    for i in range(n):
        total += state
        state += 1
    return total


def later(n, rate):
    total = 0
    state = rate
    for i in range(n):
        total += state
        state += 1
    return total


def shifted(a, n):
    total = 0
    for i in range(a, a+n):
        total += i
    return total


def with_default(a, n=10**12):
    total = 0
    for i in range(n):
        total += i + a
    return total


def assigned(n, other):
    total = 0
    n = other
    for i in range(n):
        total += i
    return total


def assigned_first(n, other):
    n = other
    total = 0
    for i in range(n):
        total += i
    return total


def replace_count(n, other):
    n = 501
    for i in range(n):
        other += i
    return other


def nested(n, other):
    total = 0
    for i in range(n):
        for j in range(other):
            total += i+j
    return total


def as_sum(n, rate):
    return sum(i*rate for i in range(n))


def constant(n, rate):
    total = 0
    for i in range(501):
        total += i*rate
    return total


def effect(n, callback):
    total = 0
    for i in range(n):
        total += callback(i)
    return total


def real(loops, fn, args, kw):
    """Check the actual argument-aware path, including both early tests."""
    plan = loops._plan(fn, args, kw)
    request = plan.prepare(fn, args, kw) if plan is not None else None
    return request[0] if request is not None else "original"


def challenge(engines):
    Old, New, release, trial = engines
    engine = New(verify=True)
    enabled = trial._FOR is not None
    if enabled:
        assert len(trial._COUNTS) == 3
    count = 0

    def check(f, args, kw, hit):
        nonlocal count
        assert trial._small_count(f, args, kw) == (hit and enabled), (f.__name__, args, kw)
        method = real(release, f, args, kw)
        assert method == real(trial, f, args, kw) == release.loop_method(f, *args, **kw)
        assert not hit or method == "original"
        expected = capture(f, args, kw)
        assert expected == capture(partial(engine.run_loop, f), args, kw)
        count += 1

    for n in (-10**20, -1, 0, 1, 2, 8, 19, 20, 255, 256, 383, 384, 385, 386, 1000):
        for rate in (-10**10, 0, 1, 10**10):
            check(plain, (rate, n), {}, n <= 384)
            check(prior, (rate, n), {}, n <= 384)
            check(later, (n, rate), {}, n <= 384)
            check(with_default, (rate, n), {}, n <= 384)
            check(shifted, (rate, n), {}, False)
            check(as_sum, (n, rate), {}, False)
            check(plain, (rate,), {"n": n}, False)
    for f in (assigned, assigned_first, replace_count, nested, constant):
        check(f, (2, 501), {}, False)
    for args in ((True, 0), (0, 1.5), (0, None), (0, True), (0,), (0, 8, 1)):
        check(plain, args, {}, args == (True, 0))
    assert not trial._small_count(with_default, (1,), {})
    assert not trial._small_count(with_default, (), {"a": 1})
    for f, args, kw, n, a in (
        (with_default, (1,), {}, 10**12, 1),
        (with_default, (), {"a": 2}, 10**12, 2),
        (with_default, (3, 10**12+17), {}, 10**12+17, 3),
    ):
        assert real(release, f, args, kw) == real(trial, f, args, kw) != "original"
        assert engine.run_loop(f, *args, **kw) == n*(n-1)//2 + n*a
    assert not trial._small_count(plain, (1, 10**60), {})
    assert not trial._small_count(plain, (1, 2), {"rate": 2})
    calls = []

    def success(i):
        calls.append(i)
        return i

    def trouble(i):
        calls.append(i)
        if i == 2:
            raise ArithmeticError("interrupted")
        return i

    assert trial._small_count(effect, (4, success), {}) == enabled
    assert engine.run_loop(effect, 4, success) == 6 and calls == [0, 1, 2, 3]
    calls.clear()
    try:
        engine.run_loop(effect, 4, trouble)
    except ArithmeticError as error:
        assert error.args == ("interrupted",)
    else:
        raise AssertionError("an exception disappeared")
    assert calls == [0, 1, 2]
    print("Boundary and rejection examples", count, "plus three giant answers and two effect traces")


def prior_cases(engines):
    _, New, release, trial = engines
    engine = New(verify=True)
    cases = Counter()
    giant = 0
    for group in ("power-sums/cases", "small-calls/cases", "combinations/cases",
                  "combinations/review", "routes/cases", "expressions/cases", "remainders/cases"):
        for key in NAMES:
            path = BASE / group / key / "cases.py"
            for fn, args, kw in runpy.run_path(str(path))["cases"]():
                method = release.loop_method(fn, *args, **kw)
                assert real(release, fn, args, kw) == real(trial, fn, args, kw) == method
                assert capture(partial(engine.run_loop, fn), args, kw) == capture(fn, args, kw)
                cases[method] += 1
    assert sum(cases.values()) == 4732 and cases["original"] == 3961
    for i, key in enumerate(NAMES):
        path = BASE / "small-calls" / "witnesses" / key / "witnesses.py"
        for fn, args, kw, want in runpy.run_path(str(path))["witnesses"]():
            assert real(release, fn, args, kw) == real(trial, fn, args, kw) != "original"
            assert engine.run_loop(fn, *args, **kw) == want
            giant += 1
        folder = BASE / "power-sums" / "applications" / key
        app = runpy.run_path(str(folder / "workload.py"))
        reference = runpy.run_path(str(folder / "specialist.py"))["total"]
        for seed in (0, 1, 313314, 8331950, 11501739):
            for n in (sample.HUGE, 10**13):
                args = app["generate"](seed+i, n)
                f = app["total"]
                assert real(release, f, args, {}) == real(trial, f, args, {}) == "powers"
                assert engine.run_loop(f, *args) == reference(*args)
                giant += 1
    assert giant == 418
    print("Unchanged choices for", sum(cases.values()), "cases and", giant, "giant witnesses")


def marker_check(engines):
    """Reproduce the old integration failure and require its repair on repeat."""
    _, New, _, trial = engines
    recorded = sha256((HERE / "count.py").read_bytes()).hexdigest()
    first = recorded == "dba187f9387a0c77b70f7e043179affa247e8563020248e9b02a826ae9607d67"
    marker = trial._FOR
    if marker is None or not trial._COUNTS:
        return
    trial._FOR = None
    try:
        try:
            result = New().run_loop(plain, 1000, 8)
        except TypeError:
            if not first:
                raise
            print("Reproduced the first trial's disabled-marker error")
        else:
            assert not first and result == 28000
            print("Confirmed the corrected fallback with a disabled marker")
    finally:
        trial._FOR = marker


def checks(engines):
    for line in (HERE / "frozen.sha256").read_text(encoding="ascii").splitlines():
        digest, name = line.split()
        assert sha256((sample.ROOT / name).read_bytes()).hexdigest() == digest, name
    marker_check(engines)
    challenge(engines)
    prior_cases(engines)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    with TemporaryDirectory() as root:
        checks(readers(Path(root)))
