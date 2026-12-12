"""Build and check speedups_chain or speedups_trim in a new directory using local tools."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

NATIVE = Path(__file__).resolve().parents[1]
PINS = {
    "chain": {
        "build.py": "916d30324fb4b59ff6121852fd679b4ed3585f2279a1a4fb7245caabfe4bdbe8",
        "chain.c": "e5c03c6f1f45dfb18d7f757e852f051916a670a0bd665ec63d2cd6a77d80e702",
        "chain.py": "41d88d120bf4422c7b5e1152c1890a3f5ca543c786fe7a899e63fab941ec4aac",
    },
    "trim": {
        "build.py": "3a800a4d5ffd11a4791d61f1a4aac472f788f2c0f00d73df196226fb88625491",
        "trim.c": "5783bcb8b61bfe585567bfb45cc5a4dc97a99157fec463a8e47363f2bb65d5f6",
        "trim.py": "c1a88454a0985ab6f90ce62e56d5426d85d8c9595609d172b879797dd4ccb633",
    },
}
PROBE = """
from importlib import import_module
import sys
sys.path.insert(0, sys.argv[1])
run = import_module(sys.argv[2]).run
calls = []
def evaluate(key):
    calls.append(key)
    return key.upper()
got = list(run(evaluate, [["a", "b", "a"], [], ["a", "b"]], 1))
if got != [["A", "B", "A"], [], ["A", "B"]] or calls != ["a", "b", "b"]:
    raise SystemExit("unexpected batch results or evaluator calls")
"""


def wrapper(method="chain"):
    if method not in PINS:
        raise ValueError("method must be chain or trim")
    source = NATIVE / method
    for name, digest in PINS[method].items():
        if sha256((source / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"source mismatch for {name}, check the original checkout")
    text = (source / f"{method}.py").read_bytes()
    old = f"from _{method} import _make".encode()
    if text.count(old) != 1:
        raise RuntimeError("unexpected wrapper import")
    return text.replace(old, f"from ._{method} import _make".encode())


def build(output, method="chain"):
    driver = wrapper(method)
    output = Path(output).absolute()
    # Reserve a fresh path. This also rejects files, empty directories and symlinks.
    output.mkdir(mode=0o700)
    try:
        with TemporaryDirectory(dir=output) as tmp:
            stage = Path(tmp)
            compile_extension = runpy.run_path(str(NATIVE / method / "build.py"))["build"]
            extension = compile_extension(stage / "build")
            package = stage / f"speedups_{method}"
            package.mkdir()
            extension.rename(package / extension.name)
            (package / "__init__.py").write_bytes(driver)
            command = [sys.executable, "-I", "-B", "-S", "-c", PROBE, str(stage), package.name]
            result = subprocess.run(command, cwd=stage)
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
    parser.add_argument("--method", choices=tuple(PINS), default="chain", help="use chain by default")
    args = parser.parse_args()
    try:
        print(build(args.output, args.method))
    except FileExistsError:
        parser.error("output already exists, choose a fresh path")
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
