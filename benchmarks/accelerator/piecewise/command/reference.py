"""Independent exact references and complete launch workloads."""
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
sys.path.insert(0, str(HERE.parent))
import model
from speedups.piecewise import piecewise_sum


def read(path):
    spec = spec_from_file_location("case_" + path.parent.name, path)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def reference(n, expr):
    model.validate(n, expr)
    answer = model.oracle(n, expr)
    assert type(answer) is int and piecewise_sum(n, expr) == answer
    return answer


def jobs():
    for group, n in (("Tiny", 8), ("Long", 200000)):
        for i, team in enumerate(model.NAMES):
            app = model.load("applications", team)
            length, e = app.generate(430371 + i, n)
            assert length == n
            answer = reference(n, e)
            assert model.load("specialists", team).solve(n, e) == answer
            yield group, team, n, e, answer
    for team in model.NAMES:
        rows = read(HERE / "cases" / team / "examples.py").cases()
        assert len(rows) == 2 and rows[0][0] != rows[1][0]
        for (group, length), (label, n, e) in zip((("New", 200000), ("Huge", 10**15)), rows):
            assert n == length and label.isascii()
            yield group, team + "/" + label, n, e, reference(n, e)


def inputs():
    for _, _, n, e, answer in jobs():
        yield n, e, answer
    for n, e in read(HERE.parent / "check.py").synthetic():
        yield n, e, reference(n, e)
    for team in model.NAMES:
        for _, n, e, expected in model.load("challenges", team).cases():
            assert reference(n, e) == expected
            yield n, e, expected
        for _, n, e, expected in read(HERE.parent / "overlap" / "edges" / team / "stress.py").cases():
            assert reference(n, e) == expected
            yield n, e, expected
        for _, e, expected in read(HERE.parent / "short" / "edges" / team / "stress.py").cases():
            assert reference(2, e) == expected
            yield 2, e, expected
        for group in ("applications", "new"):
            for n in (0, 1, 2, 19, 100000, 10**15):
                size, e = model.load(group, team).generate(9135, n)
                assert size == n
                yield n, e, reference(n, e)


def main():
    with TemporaryDirectory() as folder:
        source = Path(folder) / "problems.jsonl"
        with source.open("w", encoding="ascii") as out:
            count = 0
            for n, e, answer in inputs():
                print(json.dumps(dict(Problem=[n, e], Answer=str(answer))), file=out)
                count += 1
            assert count == 1296, count
        env = dict(os.environ, CURVE_CASES=str(source), GOTOOLCHAIN="local", GOPROXY="off")
        run(["go", "test", "-count=1", "-v", "main.go", "main_test.go"], cwd=HERE, env=env, check=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    main()
