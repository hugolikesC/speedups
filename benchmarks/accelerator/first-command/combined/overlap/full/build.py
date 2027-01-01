"""Build matching copies of the original and grouped packet commands offline."""
from argparse import ArgumentParser
from pathlib import Path
from shutil import copyfile
from subprocess import run
from tempfile import TemporaryDirectory
import os

HERE = Path(__file__).resolve().parent
MODULE = HERE.parents[2]
OLD = MODULE/"cmd"/"combined"
PARTS = {
    "first-command": ("cmd/combined", "curve", "rounded"),
    "query-command": ("engines/AM", "solver", "schema", "command"),
    "range-command": ("engines/AY", "solver", "schema", "command"),
    "step-command": ("engines/AS", "engines/CO", "solver", "command"),
    "walk-command": ("engines/AA", "readers/AE", "command"),
}


def materialize(target):
    for mod, folders in PARTS.items():
        source = MODULE.parent/mod
        dest = target/mod
        dest.mkdir(parents=True)
        copyfile(source/"go.mod", dest/"go.mod")
        for folder in folders:
            files = sorted((source/folder).glob("*.go"))
            assert files, folder
            (dest/folder).mkdir(parents=True)
            for f in files:
                copyfile(f, dest/folder/f.name)
    module = target/"first-command"
    shared = module/"cmd/shared"
    shared.mkdir()
    for name in ("main.go", "main_test.go", "compact.go", "envelope.go"):
        copyfile(OLD/name, shared/name)
    main = (shared/"main.go").read_text()
    assert main.count("func run(") == 1
    (shared/"main.go").write_text(main.replace("func run(", "func original("))
    copyfile(HERE.parent/"solvers/repeat_CI.go", shared/"repeat_CI.go")
    for name in ("shared.go", "more_test.go"):
        copyfile(HERE/"testdata"/name, shared/name)
    bench = module/"cmd/compare"
    bench.mkdir()
    for f in shared.glob("*.go"):
        if not f.name.endswith("_test.go"):
            copyfile(f, bench/f.name)
    main = (bench/"main.go").read_text()
    assert main.count("func main()") == 1
    (bench/"main.go").write_text(main.replace("func main()", "func commandMain()"))
    copyfile(HERE/"testdata/measure.go", bench/"measure.go")
    return module


def build(dest):
    env = dict(os.environ, GOTOOLCHAIN="local", GOWORK="off", GOPROXY="off", CGO_ENABLED="0")
    dest = dest.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as folder:
        module = materialize(Path(folder))
        for cmd in (["go", "vet", "./..."], ["go", "test", "-count=1", "./..."]):
            run(cmd, cwd=module, env=env, check=True)
        for name in ("combined", "shared", "compare"):
            run(["go", "build", "-trimpath", "-buildvcs=false", "-ldflags=-s -w",
                 "-o", str(dest/name), "./cmd/"+name], cwd=module, env=env, check=True)


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("dest", type=Path)
    build(ap.parse_args().dest)
