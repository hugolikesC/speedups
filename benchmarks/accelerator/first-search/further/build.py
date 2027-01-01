"""Build a single benchmark with three frozen controls and the new candidates."""
from argparse import ArgumentParser
from pathlib import Path
from shutil import copyfile
import re
import os
import sys
from subprocess import run
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from documents import NAMES

EARLIER = (("BY", "Prior"), ("BH", "Trie"), ("AE", "Pairs"))
METHODS = tuple(key for _,key in EARLIER) + NAMES


def build(output):
    old = HERE.parent / "solvers"
    with TemporaryDirectory() as temp:
        work = Path(temp)
        for name in NAMES:
            copyfile(HERE / "solvers" / f"scan_{name}.go", work / f"scan_{name}.go")
        for name, control in EARLIER:
            # Only rename the suffix of the original identifiers to keep both versions.
            src = (old / f"match_{name}.go").read_text()
            (work / f"old_{control}.go").write_text(re.sub(name + r"\b", control, src))
        bench = (old / "bench.go").read_text()
        names = ["match" + k for _,k in EARLIER] + ["scan" + k for k in NAMES]
        methods = "var methods = []operation{" + ",".join(names) + "}\n"
        labels = "var labels = []string{" + ",".join(f'"{k}"' for k in METHODS) + "}\n"
        text = (bench[:bench.index("var methods = ")] + methods + labels + "\n"
                + bench[bench.index("type request struct"):])
        (work / "bench.go").write_text(text)
        files = [p.name for p in sorted(work.glob("*.go"))]
        run(["go", "build", "-trimpath", "-buildvcs=false", "-o", str(output.resolve()), *files],
            cwd=work, env=dict(os.environ, CGO_ENABLED="0", GOPROXY="off", GOTOOLCHAIN="local"), check=True)


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    build(ap.parse_args().output)
