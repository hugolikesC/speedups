"""Build trusted test modules with only plain function definitions.

Use exactly the project source for each timed target. Other definitions
come from the 24 development exercises. Generate large files in a scratch
directory instead of committing copies of neighbouring functions.
"""
import ast
from hashlib import sha256
import json
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOT = BASE.parents[2]
NAMES = tuple("D G R V AA AE AM AN AS AY BD BH BJ BO BP BQ BT BU BW BY CI CJ CO CR".split())
SIZES = ("single", "ordinary", "large")
TARGETS = (0, 16 << 10, 192 << 10)
POSITIONS = ("start", "middle", "end")


def path(section, key):
    assert section in ("applications", "transfer") and key in NAMES
    return BASE / "routes" / section / key / "workload.py"


def definition(section, key, name):
    text = path(section, key).read_text(encoding="utf-8")
    node, = (t for t in ast.parse(text).body if isinstance(t, ast.FunctionDef) and t.name == name)
    # A module import must execute no application statements or default expressions.
    assert not node.decorator_list and not node.args.defaults and not node.args.kw_defaults
    assert not node.returns and not any(t.annotation for t in node.args.args)
    lines = text.splitlines(keepends=True)
    return "".join(lines[node.lineno-1:node.end_lineno]).rstrip().encode("utf-8") + b"\n"


def neighbours():
    return [definition("applications", key, name)
            for key in NAMES for name in ("generate", "total", "check")]


def module(catalog, section, index, size, turn):
    key = NAMES[index]
    target = definition(section, key, "total")
    pos = (index + turn - 1) % 3
    pieces = []
    length = 0
    while length < TARGETS[SIZES.index(size)]:
        j = len(pieces)
        raw = catalog[(j + index * 7 + turn * 11) % len(catalog)]
        code = b"def helper_%04d_" % j + raw[len(b"def "):] + b"\n\n"
        pieces.append(code)
        length += len(code)
    cut = (0, len(pieces) // 2, len(pieces))[pos]
    before = b"".join(pieces[:cut])
    after = b"".join(pieces[cut:])
    source = before + target + b"\n\n" + after
    line = before.count(b"\n") + 1
    assert len(source) < 512 << 10
    position = "only" if not pieces else POSITIONS[pos]
    tag = [key, size, position, len(source), line, sha256(source).hexdigest()]
    return tag, source, target


def arguments(key, turn, n):
    app = runpy.run_path(str(path("transfer", key)))
    args = app["generate"]((15593181, 25224987)[turn-1] + NAMES.index(key), n)
    raw = json.dumps(args, separators=(",", ":"), allow_nan=False).encode("ascii")
    assert tuple(json.loads(raw)) == args
    return args, raw, app["total"](*args)
