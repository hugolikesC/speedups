"""Run archived benchmark checks in a disposable checkout with the pinned initializer."""
from contextlib import contextmanager
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
HISTORICAL = "7e8ff3268f0d9787a8b1c712604c601db9bb105d2b06363aac51c3df25bb1bca"


@contextmanager
def snapshot():
    original = (ROOT / "benchmarks/archive/initializer.py").read_bytes()
    if sha256(original).hexdigest() != HISTORICAL:
        raise ValueError("archived initializer changed")
    with TemporaryDirectory(prefix="speedups-replay-") as tmp:
        copy = Path(tmp).resolve()
        for folder in ("speedups", "benchmarks", "tests", "docs", "tools", "examples"):
            shutil.copytree(ROOT / folder, copy / folder,
                            ignore=shutil.ignore_patterns("__pycache__", ".*", "*.pyc"))
        for name in ("pyproject.toml", "README.md"):
            shutil.copyfile(ROOT / name, copy / name)
        (copy / "speedups/__init__.py").write_bytes(original)
        yield copy


def main():
    if len(sys.argv) < 2:
        raise SystemExit("pass a repository-relative Python script and arguments")
    env = os.environ.copy()
    for name in ("PYTHONOPTIMIZE", "PYTHONPATH"):
        env.pop(name, None)
    with snapshot() as folder:
        script = (folder / sys.argv[1]).resolve()
        if not script.is_relative_to(folder) or script.suffix != ".py" or not script.is_file():
            raise SystemExit("expected a local benchmark script in the snapshot")
        code = subprocess.call([sys.executable, "-B", str(script), *sys.argv[2:]],
                               cwd=folder, env=env)
    raise SystemExit(code)


if __name__ == "__main__":
    main()
