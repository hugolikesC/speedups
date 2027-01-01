"""Build the 24 Go solvers and replay a cross-language reference corpus."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
from shutil import copyfile
from subprocess import PIPE, run
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import check
import model
from measure import NAMES, SIZES, GROUPS, jobs


def build(dest):
    sources = sorted((HERE / "solvers").glob("solve_*.go"))
    assert {f.stem for f in sources} == {"solve_"+k for k in NAMES}
    env = dict(os.environ, GOTOOLCHAIN="local", CGO_ENABLED="0", GOWORK="off", GOPROXY="off")
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        for src in [HERE/"bench.go", *sources]:
            copyfile(src, tmp/src.name)
        inputs = sorted(p.name for p in tmp.glob("*.go"))
        run(["go", "vet", *inputs], cwd=tmp, check=True, env=env)
        run(["go", "build", "-trimpath", "-buildvcs=false", "-o", str(dest.resolve()), *inputs],
            cwd=tmp, env=env, check=True)
    print("Built the Go comparison")


def request(label, args, want, plan):
    n, a, b, d, c = args
    return json.dumps(dict(Label=label, N=n, A=a, B=b, D=d, Weights=c, Want=str(want), Plan=plan),
                      ensure_ascii=True, separators=(",", ":")).encode("ascii") + b"\n"


def checked(binary, mode, records):
    result = run([str(binary.resolve(strict=True)), mode], input=b"".join(records),
                 stdout=PIPE, check=True, timeout=180)
    output = result.stdout.splitlines()
    assert json.loads(output[0]) == list(NAMES)
    assert int(output[-1]) == len(records)
    assert len(output) == 2 + (len(records) if mode != "check" else 0)
    return [json.loads(line) for line in output[1:-1]]


def checks(binary):
    for group in ("synthetic", "applications", "transfer", "manual"):
        records = []
        for j, (args, expected) in enumerate(check.batches(group)):
            model.validate(*args)
            answer = model.oracle(*args)
            assert expected is None or answer == expected
            records.append(request(f"{group}/{j}", args, answer, []))
        checked(binary, "check", records)
        print(group, len(records), "passed", flush=True)
    records = []
    for group in GROUPS:
        for (name, n, _), args, want, _ in jobs(group):
            records.append(request(f"{group}/{name}/{n}", args, want, []))
    for j, name in enumerate(NAMES):
        form = model.load("forms", name)
        for size in SIZES:
            args = form.typed(form.generate(282916+j, size))
            model.validate(*args)
            records.append(request(f"forms/{name}/{size}", args, model.oracle(*args), []))
    assert len(records) == 216
    checked(binary, "check", records)
    print("Application checks passed on another", len(records), "inputs")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("build", "check"))
    p.add_argument("binary", type=Path)
    args = p.parse_args()
    (build if args.mode == "build" else checks)(args.binary)
