"""Build a standalone local experiment from the pinned solver and candidates."""
from argparse import ArgumentParser
from pathlib import Path
import os
from shutil import copyfile
from subprocess import run
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def build(dest):
    body = (HERE.parent / "main.go").read_text(encoding="utf-8")
    before = "return p.sum(tree), nil"
    assert body.count(before) == 1 and body.count("func main() {") == 1
    body = body.replace(before, "return selected(&p, tree), nil")
    body = body.replace("func main() {", "func curveMain() {")
    files = sorted((HERE / "solvers").glob("fast_*.go"))
    assert len(files) == 24
    env = dict(os.environ, GOTOOLCHAIN="local", CGO_ENABLED="0", GOWORK="off", GOPROXY="off")
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "base.go").write_text(body, encoding="utf-8")
        for source in [HERE / "bench.go", *files]:
            copyfile(source, work / source.name)
        names = sorted(p.name for p in work.glob("*.go"))
        run(["go", "vet", *names], env=env, cwd=work, check=True)
        run(["go", "build", "-trimpath", "-buildvcs=false", "-o", str(dest.resolve()), *names],
            env=env, cwd=work, check=True)
    print("Built a test program with 25 methods")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("enable assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("dest", type=Path)
    build(p.parse_args().dest)
