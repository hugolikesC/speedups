"""Verify a wheel installed in a fresh virtual environment."""
from importlib.metadata import distribution
from pathlib import Path
from random import Random
from types import SimpleNamespace
import runpy
import sys
import sysconfig

if not __debug__ or sys.prefix == sys.base_prefix or not sys.flags.isolated:
    raise SystemExit("Use a fresh virtual environment with python -IB installed.py wheel.whl")

here = Path(__file__).resolve().parent
pack = SimpleNamespace(**runpy.run_path(str(here / "pack.py")))
p = Path(sys.argv[1])
t = pack.target()
assert p.name == f"{pack.STEM}-{t.tag}.whl"
image = pack.inspect(t, p.read_bytes())
root = Path(sysconfig.get_path("platlib")).resolve() / "speedups_prefix"
assert root.is_relative_to(Path(sys.prefix).resolve())
dist = distribution("speedups-prefix")
assert dist.version == pack.VERSION and not dist.requires
assert Path(dist.locate_file("speedups_prefix")).resolve() == root
for path, data in pack.payload(t, image).items():
    if path.startswith("speedups_prefix/"):
        file = root / Path(path).name
        assert not file.is_symlink() and file.read_bytes() == data

from speedups_prefix import _fanout, rank, __version__

assert Path(_fanout.__file__).resolve() == root / t.filename
assert rank is _fanout.rank and __version__ == pack.VERSION
runpy.run_path(str(here / "example.py"))
test = SimpleNamespace(**runpy.run_path(str(here / "stress.py")))
edge = SimpleNamespace(**runpy.run_path(str(here / "edges.py")))
assert test.matrix(rank) == 7068
test.contract(rank)
test.cleanup(rank)
test.reentry(rank)
assert test.interruption(rank) == "passed"
assert sum(edge.check(rank, *args) for args in edge.cases()) == 1272

rng = Random(0x15B281)
# Force troublesome label boundaries, embedded zeros, and a mix of key lengths.
letters = ("", "a", "\0", "ÿ", "\u0100", "\u0301", "\ud800", "字", "🎯", "𐀀")
tests = 0
for i in range(120):
    n = rng.choice((127, 128, 129, 256, 513, 2048, 4097))
    alphabet = ["".join(rng.choices(letters, k=rng.randrange(2, 15))) for _ in range(31)]
    prefix = "x" * (i % 10)
    def pair():
        s = prefix + rng.choice(alphabet)
        b = rng.randrange(256).to_bytes(2, "big") + b"\0" * rng.randrange(7)
        v = rng.choice((0, 1, 1 << 72, -1 << 83, rng.randrange(-1111, 1111)))
        keys = (s, b, v)
        return keys[i % 3], keys[(i // 3) % 3]
    rows = tuple((*pair(), j) for j in range(n))
    expected = sorted(rows, key=lambda row: (row[0], row[1]))
    for limit in (1, 64, 65, n // 4, n // 2, n - 1, None):
        for args in ((0, 1), (lambda row:row[0], lambda row:row[1])):
            result = rank(rows, *args, limit=limit)
            assert type(result) is tuple and len(result) == len(expected[:limit])
            assert all(x is y for x, y in zip(result, expected))
            tests += 1

print(t.tag, "verified installed files, 7068 matrix cases, 1272 edge checks and",
      tests, "additional differential comparisons")
