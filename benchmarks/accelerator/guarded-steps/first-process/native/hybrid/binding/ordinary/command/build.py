"""Link the ordinary command to the existing StepFast crate using local Cargo outputs."""
from argparse import ArgumentParser
import os
from pathlib import Path
from subprocess import run

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def build(target, existing=False, test=False):
    env = dict(os.environ, CARGO_TARGET_DIR=str(target))
    if not existing:
        run(["cargo", "build", "--manifest-path", ROOT/"Cargo.toml",
             "--release", "--locked", "--lib"], env=env, check=True)
    release = target/"release"
    lib = release/"libstepfast.rlib"
    if not lib.is_file():
        raise FileNotFoundError(lib)
    deps = sorted({p.parent for p in release.rglob("*.rlib") if p.parent != release})
    if not deps:
        raise FileNotFoundError("use a local Cargo build with dependency outputs")
    output = release/("looprun-tests" if test else "looprun")
    cmd = ["rustc", "--edition=2021", "-Funsafe-code", "-Dwarnings", "-C", "opt-level=3",
           "-C", "strip=symbols", "--remap-path-prefix=" + str(HERE) + "=command",
           "--remap-path-prefix=" + str(Path.home()) + "=home",
           "--extern", "stepfast=" + str(lib)]
    for directory in deps:
        cmd += ["-L", "dependency=" + str(directory)]
    if test:
        cmd.append("--test")
    result = run([*cmd, "main.rs", "-o", output], cwd=HERE)
    if result.returncode:
        raise SystemExit(result.returncode)
    return output


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--existing", action="store_true")
    parser.add_argument("--test", action="store_true")
    opt = parser.parse_args()
    print(build(opt.target.resolve(), opt.existing, opt.test))
