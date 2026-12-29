"""Verify the standalone maps against their sources and use them without an installation."""
import ast
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "export_first.py"
ARTIFACT = ROOT / "examples" / "drop-in" / "speedups_first.py"
PIN = "ebcac1b1d2274bd11a6b1be4e7e809292860903e333aecdecbd3ebd527f0f1f5"
PYTHON = [sys.executable, "-I", "-B", "-S", "-bb"]

# Give the fresh interpreter a single directory containing just speedups_first.py.
ISOLATED = r'''
import sys
sys.path[:] = [sys.argv[1]]
before = set(sys.modules)
import speedups_first as mod
from speedups_first import map_once, map_stages
assert mod.__all__ == ("map_once", "map_stages")
assert {k for k in vars(mod) if not k.startswith("__")} == {"map_once", "map_stages", "_direct"}
assert map_once(abs, ()) == map_stages(abs, str, ()) == ()
assert map_once(str.strip, (" AA ", " B ") * 512) == ("AA", "B") * 512
assert map_stages(abs, str, (-2, 2, 6)) == ("2", "2", "6")

calls = []
items = tuple(range(8192))
for n in (1, 2):
    result = map_stages(lambda x: x // 64, calls.append, items)
    assert type(result) is tuple and result == (None,) * len(items)
    assert calls == list(range(128)) * n

class Unsafe(int):
    def forbidden(*args):
        raise AssertionError
    __eq__ = __hash__ = __int__ = forbidden

mixed = (1, True, Unsafe(1), 1.0, "x", b"x") * 100
assert map_once(type, mixed) == tuple(map(type, mixed))
assert map_stages(lambda x: x, type, mixed) == tuple(map(type, mixed))
for exc in (KeyError, StopIteration):
    def fail(x):
        if x == -3:
            raise exc()
        return x
    row = (1,) * 4097 + (-3,)
    for run, args in [(map_once, (fail,)), (map_stages, (fail, int)), (map_stages, (int, fail))]:
        try:
            run(*args, row)
        except (KeyError, RuntimeError) as error:
            assert type(error) is (RuntimeError if exc is StopIteration else exc)
        else:
            raise AssertionError("callback error lost")
    assert map_stages(int, int, row) == map_once(int, row) == row
assert set(sys.modules) - before == {"speedups_first"}
'''


def command(flag, path, *, tool=TOOL, failure=None):
    result = subprocess.run([*PYTHON, str(tool), flag, str(path)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if failure:
        assert result.returncode == 2 and failure in result.stderr
    else:
        assert result.returncode == 0, result.stderr
        assert result.stdout.split()[0].decode("ascii") == PIN


def main():
    if not __debug__:
        raise SystemExit("enable assertions")
    original = (ROOT / "speedups" / "first.py").read_bytes()
    raw = ARTIFACT.read_bytes()
    assert sha256(raw).hexdigest() == PIN
    # Independent of the exporter's AST selection, the entire original tail must match.
    marker = b"\ndef _direct(function, items):\n"
    assert raw[raw.index(marker):] == original[original.index(marker):]
    assert not any(isinstance(node, (ast.Import, ast.ImportFrom)) for node in ast.walk(ast.parse(raw)))
    command("--check", ARTIFACT)
    with TemporaryDirectory() as folder:
        root = Path(folder).resolve()
        target = root / "speedups_first.py"
        command("--out", target)
        assert target.read_bytes() == raw
        command("--check", target)
        command("--out", target, failure=b"unused path")
        assert list(root.iterdir()) == [target]
        subprocess.run([*PYTHON, "-c", ISOLATED, str(root)], check=True, cwd=root)
        assert list(root.iterdir()) == [target]
        for changed in (raw[:-1], raw+b"\n", raw.replace(b"4096", b"8192", 1)):
            target.write_bytes(changed)
            command("--check", target, failure=b"differs")
        clone = root / "tools" / "export_first.py"
        clone.parent.mkdir()
        clone.write_bytes(TOOL.read_bytes())
        (root / "speedups").mkdir()
        (root / "speedups" / "first.py").write_bytes(original+b"\n")
        command("--out", root / "drift.py", tool=clone, failure=b"pinned")
        assert not (root / "drift.py").exists()
    print("Verified byte identity, isolated maps, errors, source pin and output safeguards.")


if __name__ == "__main__":
    main()
