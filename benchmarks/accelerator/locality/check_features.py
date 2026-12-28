"""Audit feature sources and exercise both visible example seeds without measuring."""
import ast
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CODES = tuple((chr(64 + i // 26) if i >= 26 else "") + chr(65 + i % 26) for i in range(99))
ALLOWED = set("all any abs bool bytes dict enumerate frozenset int len list max min "
              "range set sum tuple zip".split())
NODES = set("""Module Expr FunctionDef arguments arg Constant Return Name Load Store BinOp
BoolOp UnaryOp Subscript Slice Tuple List Dict Set Assign AugAssign Compare If IfExp For
Break Continue Call keyword comprehension ListComp SetComp DictComp GeneratorExp Add Sub
Mult Div FloorDiv Mod UAdd USub Not Is IsNot In NotIn Eq NotEq Gt GtE Lt LtE And Or
BitAnd BitOr""".split())


def check_source(path):
    """Check the conventions of this trusted collection. No sandbox is provided."""
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    assert "__" not in source and len(tree.body) == 2
    doc = ast.get_docstring(tree)
    assert doc and doc.isascii()
    function = tree.body[1]
    assert isinstance(function, ast.FunctionDef) and function.name == "group"
    assert not function.decorator_list and not function.returns
    assert ast.unparse(function.args) == "payload"
    assert sum(bool(line.strip()) for line in source.splitlines()) <= 32
    for node in ast.walk(tree):
        assert type(node).__name__ in NODES, type(node).__name__
        if isinstance(node, ast.Call):
            assert isinstance(node.func, ast.Name) and node.func.id in ALLOWED
        if isinstance(node, ast.FunctionDef):
            assert node is function
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            assert node.id not in ALLOWED
        if isinstance(node, ast.Subscript):
            assert not isinstance(node.ctx, ast.Store)


def load(path):
    spec = spec_from_file_location("checked_" + path.stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run():
    if not __debug__:
        raise RuntimeError("enable assertions")
    folder = HERE / "features"
    assert set(p.stem for p in folder.glob("*.py")) == set(CODES)
    results = Counter()
    for code in CODES:
        feature = folder / (code + ".py")
        check_source(feature)
        group = load(feature).group
        app = load(HERE.parent / "recipes" / code / "example.py")
        observed = []
        for seed in (1, 2):
            inputs = app.inputs(seed)
            assert tuple(inputs) == ("local", "turnover")
            for payload in inputs.values():
                tag = group(payload)
                assert type(tag) is bool and tag is group(payload), code
                observed.append(tag)
        results[tuple(observed)] += 1
    print("Checked", len(CODES), "features on", len(CODES) * 4, "jobs")
    print("Visible seed labels, local and turnover in order")
    for pattern, count in sorted(results.items()):
        print("".join(str(int(x)) for x in pattern), count)


if __name__ == "__main__":
    run()
