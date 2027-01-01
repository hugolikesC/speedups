"""Build identical Go front ends for three search strategies and two controls."""
from argparse import ArgumentParser
from pathlib import Path
from shutil import copyfile
from subprocess import run
from tempfile import TemporaryDirectory
import os

HERE = Path(__file__).resolve().parent
SOLVERS = HERE.parent / "solvers"
BUILDS = ("speedfind", "direct", "outside", "trie", "pairs")
SELECT = ("BY", "Direct", "Outside", "BH", "AE")


def source(label):
    if label in ("Direct", "Outside"):
        base = (SOLVERS / "bench.go").read_text()
        raw = base[base.index("func match" + label + "("):]
        return 'package main\n\nimport "bytes"\n\n' + raw[:raw.index("\nfunc ")]
    return (SOLVERS / f"match_{label}.go").read_text()


def build(out, rust):
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    assert (HERE / "match.go").read_bytes() == (SOLVERS / "match_BY.go").read_bytes()
    main = (HERE / "main.go").read_text()
    assert main.count("matchBY(") == 1
    for name, label in zip(BUILDS, SELECT, strict=True):
        with TemporaryDirectory() as tmp:
            d = Path(tmp)
            copyfile(HERE / "go.mod", d / "go.mod")
            (d / "main.go").write_text(main.replace("matchBY(", "match" + label + "("))
            (d / "match.go").write_text(source(label))
            run(["go", "build", "-trimpath", "-buildvcs=false", "-ldflags=-s -w -buildid=",
                 "-o", str(out / name), "."], cwd=d, check=True,
                env=dict(os.environ, CGO_ENABLED="0", GOPROXY="off", GOTOOLCHAIN="local"))
    if rust:
        target = out / "build"
        run(["cargo", "build", "--release", "--locked", "--target-dir", str(target)],
            cwd=HERE / "rust", check=True)
        path = out / "ac-control"
        copyfile(target / "release" / path.name, path)
        path.chmod(0o755)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--skip-rust", action="store_true")
    settings = p.parse_args()
    build(settings.out, not settings.skip_rust)
