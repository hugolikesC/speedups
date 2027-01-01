"""Replay earlier loop studies against the exact dispatcher they measured."""
from hashlib import sha256
from pathlib import Path
from shutil import copyfile, copytree, ignore_patterns
from subprocess import run
import sys
from tempfile import TemporaryDirectory


BASE = Path(__file__).resolve().parent.parent
ROOT = BASE.parents[2]
ORIGINAL = "5d66daba328479d317b95f15bec3e734af3adf35d944f660f6670a529f6aca6c"


def replay(script):
    """Leave frozen harnesses and their recorded source inventories intact."""
    script = Path(script).resolve()
    relative = script.relative_to(BASE)
    both = relative.as_posix() == "single-count/audit.py" and (script.parent / "corrected").is_dir()
    if not both and sha256((ROOT / "speedups/loops.py").read_bytes()).hexdigest() == ORIGINAL:
        return
    saved = BASE / "release043/loops.py"
    if sha256(saved.read_bytes()).hexdigest() != ORIGINAL:
        raise RuntimeError("Archived loop dispatcher differs from 0.43")
    with TemporaryDirectory() as folder:
        root = Path(folder)
        bench = root / BASE.relative_to(ROOT)
        omit = ignore_patterns("__pycache__", "*.pyc", "*.so", "*.pyd", ".DS_Store")
        copytree(BASE, bench, ignore=omit)
        copytree(ROOT / "speedups", root / "speedups", ignore=omit)
        copyfile(saved, root / "speedups/loops.py")
        target = bench / relative
        command = [sys.executable, "-IBS", "-bb", str(target), "verify"]
        if both:
            # Move the second set aside so the child verifies exactly one run.
            corrected = root / "second"
            (target.parent / "corrected").rename(corrected)
        run(command, cwd=target.parent, check=True)
        if both:
            for name in ("count.py", "frozen.sha256", "TABLES.md", "SUBSET.md"):
                copyfile(corrected / name, target.parent / name)
            (target.parent / "measurements").rename(root / "first")
            (corrected / "measurements").rename(target.parent / "measurements")
            run(command, cwd=target.parent, check=True)
    raise SystemExit(0)
