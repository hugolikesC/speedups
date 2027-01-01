"""Check lexical locations and the code-line hint without executing samples."""
import ast
from collections import Counter
from hashlib import sha256
from pathlib import Path
import runpy
import sys
from types import CodeType

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[3]), str(HERE.parent)]
from fixtures import NAMES
from release038._loop_excerpt import extract


def sources(group):
    for key in NAMES:
        path = HERE / group / key / "samples.py"
        items = list(runpy.run_path(str(path))["cases"]())
        assert 5 <= len(items) <= 12
        for index, (raw, first, name) in enumerate(items):
            assert type(raw) is bytes and 0 < len(raw) <= 12*1024, (key, index)
            assert type(name) is str and name.isascii() and type(first) is int and first > 0
            yield key, index, raw, first, name


def check(raw, first, name):
    # Compiling the samples recovers the same code-line hints as a loaded
    # function. Never execute either a whole sample or a proposed excerpt.
    module = compile(raw, "sample.py", "exec", dont_inherit=True)
    items = [c for c in module.co_consts
             if type(c) is CodeType and c.co_firstlineno == first and c.co_name == name]
    nodes = [t for t in ast.parse(raw).body if isinstance(t, ast.FunctionDef)
             and t.lineno == first and t.name == name]
    assert len(nodes) <= 1
    last = first
    if items:
        last = max((n for _,_,n in items[0].co_lines() if n is not None), default=first)
    part = extract(raw, first, name, last)
    if part is None:
        return "deferred" if nodes else "rejected"
    try:
        tree = ast.parse(part)
    except (SyntaxError, ValueError):
        return "parse_fallback"
    if (len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef)
            or tree.body[0].name != name or tree.body[0].lineno != 1 or tree.body[0].decorator_list):
        return "shape_fallback"
    if not nodes:
        return "absent"
    if ast.dump(nodes[0]) != ast.dump(tree.body[0]):
        return "different"
    return "matched"


def run():
    counts = {}
    for group in ("cases", "holdout"):
        counter = Counter()
        files = set()
        for key, index, raw, first, name in sources(group):
            result = check(raw, first, name)
            assert result not in ("absent", "different"), (group, key, index, result)
            counter[result] += 1
            files.add(sha256(raw).hexdigest())
        print(group, sum(counter.values()), "requests in", len(files), "unique samples", dict(counter))
        counts[group] = counter
    return counts


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    run()
