"""Build and check speedups_chain in a new directory using local tools."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

SOURCE = Path(__file__).resolve().parents[1] / "chain"
PINS = {
    "build.py": "916d30324fb4b59ff6121852fd679b4ed3585f2279a1a4fb7245caabfe4bdbe8",
    "chain.c": "e5c03c6f1f45dfb18d7f757e852f051916a670a0bd665ec63d2cd6a77d80e702",
    "chain.py": "41d88d120bf4422c7b5e1152c1890a3f5ca543c786fe7a899e63fab941ec4aac",
}
PROBE = """
import sys
sys.path.insert(0, sys.argv[1])
from speedups_chain import run
calls = []
def evaluate(key):
    calls.append(key)
    return key.upper()
got = list(run(evaluate, [["a", "b", "a"], [], ["a", "b"]], 1))
if got != [["A", "B", "A"], [], ["A", "B"]] or calls != ["a", "b", "b"]:
    raise SystemExit("unexpected batch results or evaluator calls")
"""


def wrapper():
    for name, digest in PINS.items():
        if sha256((SOURCE / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"source mismatch for {name}, check the original checkout")
    text = (SOURCE / "chain.py").read_bytes()
    old = b"from _chain import _make"
    if text.count(old) != 1:
        raise RuntimeError("unexpected wrapper import")
    return text.replace(old, b"from ._chain import _make")


def build(output):
    driver = wrapper()
    output = Path(output).absolute()
    # Reserve a fresh path. This also rejects files, empty directories and symlinks.
    output.mkdir(mode=0o700)
    try:
        with TemporaryDirectory(dir=output) as tmp:
            stage = Path(tmp)
            compile_extension = runpy.run_path(str(SOURCE / "build.py"))["build"]
            extension = compile_extension(stage / "build")
            package = stage / "speedups_chain"
            package.mkdir()
            extension.rename(package / extension.name)
            (package / "__init__.py").write_bytes(driver)
            result = subprocess.run([sys.executable, "-I", "-B", "-S", "-c", PROBE, str(stage)],
                                    cwd=stage)
            if result.returncode:
                raise RuntimeError("failed to import or check the staged package")
            package.rename(output / package.name)
    except BaseException:
        # Never recursively remove the output directory, even on failure.
        try:
            output.rmdir()
        except OSError:
            pass
        raise
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="a nonexistent directory with an existing parent")
    args = parser.parse_args()
    try:
        print(build(args.output))
    except FileExistsError:
        parser.error("output already exists, choose a fresh path")
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
