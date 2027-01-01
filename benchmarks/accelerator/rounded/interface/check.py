"""Check the public methods, direct strategy, exact results and rejected formulas."""
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[3]), str(HERE.parent)]
from speedups.accelerator import Accelerator
from speedups._rounded_query import read
from speedups.rounded import rounded_query, rounded_sum
from speedups._rounded_check import oracle
import model
from check import batches


def edges():
    successes = rejected = 0
    runner = Accelerator(verify=True)
    for name in model.NAMES:
        source = HERE / "edge" / name / "cases.py"
        cases = runpy.run_path(str(source))["cases"]()
        assert len(cases) == len({row[0] for row in cases}) == 6
        for i, (label, text, params, want) in enumerate(cases):
            assert (want is None) == (i >= 3)
            if want is None:
                for function in (rounded_query, runner.rounded_query):
                    try:
                        function(text, params)
                    except (TypeError, ValueError):
                        continue
                    raise AssertionError((name, label, "accepted invalid data"))
                rejected += 1
            else:
                args = read(text, params)
                assert args[0] <= 64 and type(want) is int
                assert model.direct(*args) == want == rounded_query(text, params)
                assert runner.rounded_query(text, params) == want
                successes += 1
    print("Valid edge cases", successes, "and rejections", rejected)


def queries():
    engine = Accelerator(verify=True)
    direct = Accelerator(strategy="direct")
    count = 0
    for j, name in enumerate(model.NAMES):
        form = model.load("forms", name)
        for seed in (0, 1, 7, 321804+j, 2**63, 299177+j):
            for n in (0, 1, 2, 8, 39, 512, 200000, 10**15):
                params = form.generate(seed, n)
                original = params.copy()
                args = form.typed(params)
                assert args == read(form.SOURCE, params), (name, seed, n)
                want = oracle(*args)
                assert type(want) is int and want == direct.rounded_query(form.SOURCE, params)
                assert engine.rounded_query(form.SOURCE, params) == want == rounded_sum(*args)
                if n <= 512:
                    assert form.direct(params) == want
                assert original == params
                count += 1
    print("Matched", count, "generated formulas")


def typed():
    engine = Accelerator(verify=True)
    count = 0
    for group in ("synthetic", "manual", "applications", "transfer"):
        for args, expected in batches(group):
            result = engine.rounded_sum(*args)
            assert result == rounded_sum(*args)
            if expected is not None:
                assert result == expected
            count += 1
    print("Verified", count, "public typed calls")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    edges()
    queries()
    typed()
