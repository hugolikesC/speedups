"""Compare the command matcher with Python byte membership, including raw bytes."""
from pathlib import Path
import runpy
from shutil import copyfile
from subprocess import run
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from documents import NAMES, verify, request, cases, inputs
from measure import invoke


def more(seed):
    for i, name in enumerate(NAMES):
        make = runpy.run_path(str(HERE / "cases" / name / "cases.py"))["cases"]
        examples = tuple(make(seed + 23*i))
        assert len(examples) == 8 and examples == tuple(make(seed + 23*i)), name
        for j, (files, words) in enumerate(examples):
            verify(files, words)
            assert 2 <= len(files) <= 192 and max(map(len,files)) <= 65536, (name,j)
            assert 18000 <= sum(map(len,files)) <= 96000, (name,j)
            assert 32 <= len(words) <= 640 and sum(map(len,words)) <= 65536, (name,j)
            assert len({w for w in words if len(w) >= 2}) >= 20, (name,j)
            assert any(w in f for f in files for w in words), (name,j)
            assert any(all(w not in f for f in files) for w in words), (name,j)
            yield f"further/{name}/{j}", files, words


def check():
    # The harness tests input retention and checks a second, unrelated result.
    with TemporaryDirectory() as tmp:
        d = Path(tmp)
        copyfile(HERE / "go.mod", d / "go.mod")
        copyfile(HERE / "match.go", d / "match.go")
        main = (HERE.parent / "solvers" / "bench.go").read_text()
        a = main.index("var methods = ")
        b = main.index("type request struct")
        signature = 'var methods = []operation{matchBY}\nvar labels = []string{"BY"}\n\n'
        (d / "bench.go").write_text(main[:a]+signature+main[b:])
        run(["go", "build", "-trimpath", "-buildvcs=false", "-o", "bench", "."], cwd=d, check=True)
        import measure
        measure.METHODS = ("BY",)
        count = 0
        for label, seq in (("checks",cases()), ("jobs",inputs()),
                           ("more1",more(99612)), ("more2",more(341950))):
            jobs = list(seq)
            failures, = invoke(d / "bench", "check", (request(str(i), f, w)
                                      for i, (_,f,w) in enumerate(jobs)))
            if failures:
                i = int(failures["BY"].split(" ")[0])
                raise AssertionError((label,jobs[i][0],failures))
            print("Checked", label, len(jobs), flush=True)
            count += len(jobs)
        assert count == 1431


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    check()
