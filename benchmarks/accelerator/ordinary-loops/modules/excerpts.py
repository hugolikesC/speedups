"""Compare excerpt suggestions with real top-level functions. Parse only."""
from collections import Counter
import ast
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from screen import NAMES, readers


def cases():
    for key in NAMES:
        file = HERE / "cases" / key / "samples.py"
        items = list(runpy.run_path(str(file))["cases"]())
        assert 5 <= len(items) <= 12, (key, len(items))
        for index, (source, line, name) in enumerate(items):
            assert type(source) is bytes and 0 < len(source) <= 3000, (key, index)
            assert type(line) is int and line > 0 and type(name) is str and name.isascii()
            try:
                tree = ast.parse(source)
            except Exception as e:
                raise AssertionError((key, index)) from e
            matching = [n for n in tree.body
                        if isinstance(n, ast.FunctionDef) and n.lineno == line and n.name == name]
            assert len(matching) <= 1
            yield key, index, source, line, name, ast.dump(matching[0]) if matching else None


def check(f, source, first, name, expected):
    try:
        piece = f(source, first, name)
        if piece is None:
            return "miss" if expected else "declined"
        if type(piece) is not bytes or not piece:
            return "invalid"
        nodes = ast.parse(piece).body
        if len(nodes) != 1 or not isinstance(nodes[0], ast.FunctionDef):
            return "invalid"
        node = nodes[0]
        if node.name != name:
            return "wrong"
        if not expected:
            return "absent"
        return "hit" if ast.dump(node) == expected else "different"
    except Exception:
        return "invalid"


def run():
    methods, _ = readers()
    jobs = list(cases())
    hits = sum(bool(item[-1]) for item in jobs)
    print("Inputs", len(jobs), "with target", hits, "absent", len(jobs) - hits)
    scores = []
    for label, f in zip(NAMES, methods[1:], strict=True):
        counts = Counter(check(f, *item[2:]) for item in jobs)
        scores.append(counts)
        print(label, *(counts[k] for k in ("hit", "miss", "declined", "absent", "different", "wrong", "invalid")))
    return len(jobs), hits, scores


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    run()
