"""Deterministic conformance examples for reviewed entries. This is not a sandbox."""
import ast
from collections import Counter
import sys

import execution as ex
import protocol as p

ALLOWED = ("functools", "itertools", "operator")
BANNED = {"eval", "exec", "compile", "globals", "locals", "vars", "dir", "getattr", "setattr",
          "delattr", "__import__", "open", "id", "print", "input", "breakpoint"}
MARK = -511037


def structural(raw):
    if len(raw.splitlines()) > 80:
        return "length"
    try:
        tree = ast.parse(raw)
    except (SyntaxError, ValueError, TypeError):
        return "syntax"
    body = tree.body
    if (body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
            and type(body[0].value.value) is str):
        body = body[1:]
    for node in body:
        if not isinstance(node, ast.FunctionDef):
            return "definitions"
        args = node.args
        params = (*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg)
        if (node.decorator_list or node.returns or node.args.defaults or any(args.kw_defaults)
                or any(a and a.annotation for a in params) or getattr(node, "type_params", ())):
            return "definitions"
    runs = [node.args for node in body if node.name == "run"]
    if (len(runs) != 1 or len(runs[0].args + runs[0].posonlyargs) != 2 or runs[0].vararg
            or runs[0].kwarg or runs[0].kwonlyargs):
        return "signature"
    for item in ast.walk(tree):
        if isinstance(item, ast.Import) and any(a.name not in ALLOWED for a in item.names):
            return "imports"
        if isinstance(item, ast.ImportFrom) and (item.level or item.module not in ALLOWED):
            return "imports"
        if (isinstance(item, (ast.Global, ast.ClassDef)) or
                isinstance(item, ast.Name) and item.id in BANNED or
                isinstance(item, ast.Attribute) and item.attr in
                ("__globals__", "__code__", "__class__", "__dict__", "__builtins__")):
            return "restricted"
    return None


def examples(touched):
    def reject(*args):
        touched.append(True)
        raise AssertionError("opaque key operation")

    class Opaque:
        __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __hash__ = reject

    class Number(int):
        __hash__ = __eq__ = __lt__ = reject

    class Word(str):
        __hash__ = __eq__ = __lt__ = reject

    class Binary(bytes):
        __hash__ = __eq__ = __lt__ = reject

    distinct = tuple(range(9000))
    dense = (5, 0, -2, 3, 5, 2, 1, 1) * 512
    mix = (0, 1, True, 1.0, 0.0, False) * 48
    special = (None, False, 0, -1, True, (), b"", "")
    keys = (Opaque(), Opaque())
    return {
        "empty": (),
        "one": (0,),
        "short": (1, 2, 2, 1, -3),
        "equal": (9,) * 513,
        "change": dense + distinct[100:4196],
        "reverse": distinct[100:4196] + dense,
        "long": dense + distinct + dense + distinct[5010:5120],
        "collisions": tuple(i * sys.hash_info.modulus for i in range(-15, 16)) * 27 + (-1, -2),
        "text": tuple(bytes.decode(s.encode()) for s in ("", "ñ", "e\u0301", "é", "🙂") * 97),
        "binary": tuple(bytes(bytearray(b)) for b in (b"xy", b"\x00", b"", b"\xff") * 2049),
        "sentinels": tuple(range(len(special))) * 400,
        "unique": distinct,
        "mixed": mix,
        "late-mixed": dense * 2 + (True,) + dense,
        "bool": (True, False) * 128,
        "floats": (-0.0, 0.0, float("nan"), 2.75) * 36,
        "subclasses": dense + (Number(1), Word("x"), Binary(b"b")) * 30,
        "int-subclass": (Number(1), Number(1), Number(2)) * 100,
        "str-subclass": (Word("a"), Word("a"), Word("b")) * 100,
        "bytes-subclass": (Binary(b"x"), Binary(b"x"), Binary(b"y")) * 100,
        "opaque": keys * 300,
        "unhashable": ([], {"x": 2}, [3]) * 41,
        "reset": dense,
        "repeat-call": dense,
        "key-error": (4, 2, 2, 4) * 100 + (MARK, 2, 0),
        "ordinary": distinct[:36] + (MARK, 0),
        "late-error": dense * 2 + (MARK, 3),
        "mixed-error": (True, False, 2, MARK, 1),
        "stop-short": (3, MARK, 1),
        "stop-repeat": (0, 1, MARK, 2) * 512,
        "stop-late": dense * 2 + (MARK, 2),
        "stop-mixed": dense + (True, MARK, False),
    }


def probe_case(run, name, items):
    kind = type(items[0]) if items else None
    reuse = kind in (int, str, bytes) and all(type(x) is kind for x in items)
    specials = (None, False, 0, -1, True, (), b"", "")
    error = None
    if name.startswith("stop-"):
        error = StopIteration("probe")
    elif name == "key-error":
        error = KeyError("probe")
    elif name in ("ordinary", "late-error", "mixed-error"):
        error = ValueError("probe")
    called = []

    def value(x):
        if name == "sentinels":
            return specials[x]
        if type(x) in (int, str, bytes):
            return name, type(x).__name__, x
        return name, type(x).__name__

    def callback(x):
        called.append(x)
        if error is not None and type(x) is int and x == MARK:
            raise error
        return value(x)

    original = tuple(list(items))
    caught = None
    try:
        actual = run(callback, items)
    except (Exception, SystemExit) as exc:
        caught = exc
    if len(items) != len(original) or not all(a is b for a, b in zip(items, original)):
        return "input"
    if error is not None:
        if isinstance(error, StopIteration):
            if not isinstance(caught, RuntimeError):
                return "error"
        elif caught is not error:
            return "error"
        end = next(i for i, x in enumerate(original) if type(x) is int and x == MARK)
        original = original[:end + 1]
        if not called or type(called[-1]) is not int or called[-1] != MARK:
            return "order"
    elif caught is not None:
        return "raised"
    elif (type(actual) is not tuple or len(actual) != len(original) or
          any(type(x) is not type(y) or x != y for x, y in zip(actual, map(value, original)))):
        return "wrong"
    if not reuse:
        if len(original) != len(called):
            return "count"
        if not all(a is b for a, b in zip(called, original)):
            return "order"
    else:
        counts = Counter(original)
        if any(type(x) is not kind or x not in counts for x in called):
            return "foreign"
        seen = Counter(called)
        if set(seen) != set(counts) or any(n > counts[x] for x, n in seen.items()):
            return "count"
        if list(seen) != list(counts):
            return "order"
    return None


def exercise(run):
    problems = {}
    touched = []
    cases = examples(touched)
    p.need(tuple(cases) == p.CASES, "changed probe suite")
    for name, items in cases.items():
        touched.clear()
        try:
            issue = probe_case(run, name, items)
        except (Exception, SystemExit):
            issue = "raised"
        if issue or touched:
            problems[name] = "touched" if touched else issue
    return problems or "ok"


def inspect(path, expected):
    raw = path.read_bytes()
    p.need(p.digest(raw) == expected, "changed probe source")
    issue = structural(raw)
    if issue:
        return issue
    compiled = ex.source(path, expected)
    try:
        with ex.module(compiled, "candidate") as candidate:
            return exercise(candidate.run)
    except (Exception, SystemExit):
        return "load"


def collect(lock, entries, runtime, progress=True):
    slots = {}
    for code in p.CODES:
        status = p.excluded(lock, code)
        if not status:
            status = inspect(entries / code / "candidate.py", lock["candidates"][code])
        if progress and status != "ok":
            print("Probe", code, status)
        slots[code] = status
    record = dict(format=p.FORMAT, stage="probes", source=p.mark(lock), runtime=runtime, slots=slots)
    p.validate_probes(record, lock)
    return record
