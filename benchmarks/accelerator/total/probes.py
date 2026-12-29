"""Examples and structural filters for manually reviewed code. This is no sandbox."""
import ast
from collections import Counter
import sys

import execution as ex
import protocol as p

FALSE_VALUES = (None, False, 0, (), "", b"", (False, (0, None)), 0.0, 0j)


def structural(raw):
    if len(raw.splitlines()) > 72:
        return "length"
    try:
        tree = ast.parse(raw)
    except (SyntaxError, ValueError, TypeError):
        return "syntax"
    body = tree.body
    if ast.get_docstring(tree, clean=False) is not None:
        body = body[1:]
    for node in body:
        if not isinstance(node, ast.FunctionDef):
            return "definitions"
        args = node.args
        parameters = (*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg)
        if (node.decorator_list or node.returns or args.defaults or any(args.kw_defaults)
                or any(x and x.annotation for x in parameters) or getattr(node, "type_params", ())):
            return "definitions"
    runs = [node.args for node in body if node.name == "run"]
    if (len(runs) != 1 or len(runs[0].args + runs[0].posonlyargs) != 3 or runs[0].kwonlyargs
            or runs[0].kwarg or runs[0].vararg):
        return "signature"
    allowed = {"functools", "operator", "itertools"}
    blocked = {"eval", "exec", "compile", "globals", "locals", "vars", "dir", "getattr",
               "setattr", "delattr", "__import__", "open", "id", "print", "input", "breakpoint"}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Import) and any(x.name not in allowed for x in node.names)
                or isinstance(node, ast.ImportFrom) and (node.level or node.module not in allowed)):
            return "imports"
        if (isinstance(node, ast.Global) or isinstance(node, ast.Name) and node.id in blocked or
                isinstance(node, ast.Attribute) and node.attr in
                ("__globals__", "__code__", "__class__", "__dict__", "__builtins__")):
            return "restricted"
    return None


def typed(a, b):
    if a is b:
        return True
    if type(a) is not type(b):
        return False
    return type(b) is not tuple or (len(a) == len(b) and all(typed(x, y) for x, y in zip(a, b)))


def probe(run, items, transform, replies):
    prepared = tuple(map(transform.__getitem__, items))
    expected = tuple(map(replies.__getitem__, prepared))
    problems = []

    def guarded(values, table):
        kind = type(values[0]) if values else None
        budget = dict(Counter(values))

        def callback(x):
            if type(x) is not kind or x not in budget:
                problems.append("argument")
                raise ValueError
            if not budget[x]:
                problems.append("budget")
                raise ValueError
            budget[x] -= 1
            return table[x]
        return callback

    batch = ex.fresh(items)
    try:
        result = run(guarded(items, transform), guarded(prepared, replies), batch)
    except (Exception, SystemExit):
        return problems[0] if problems else "raised"
    if problems:
        return problems[0]
    if not ex.same(batch, items):
        return "changed"
    if type(result) is not tuple:
        return "container"
    if len(result) != len(expected):
        return "length"
    if not typed(result, expected):
        return "type"
    if result != expected:
        return "value"
    return None


def examples():
    numbers = lambda i: i - 5
    symbols = lambda i: "v" + str(i)
    binary = lambda i: i.to_bytes(3, "big")
    unicode = lambda i: ("", "π", "e\u0301", "é", "\0", "🚆", "新")[i]
    byte_keys = lambda i: (b"", b"\0", b"\xff", b"\0\0", b"\x80")[i]
    huge = lambda i: (-1)**i * (2**(65+i)+i)
    collide = lambda i: sys.hash_info.modulus * i

    # Case, logical positions, raw count, prepared count, raw encoding, key encoding
    yield "empty", 0, 0, 0, numbers, symbols
    yield "singleton", 1, 1, 1, symbols, binary
    yield "tiny", 9, 5, 3, binary, numbers
    yield "unique", 1024, 1024, 1024, symbols, symbols
    yield "raw", 1152, 9, 9, binary, symbols
    yield "intermediate", 2048, 2048, 17, numbers, binary
    yield "both", 2048, 128, 5, numbers, numbers
    yield "uneven", 111, 43, 13, symbols, numbers
    yield "late", 513, 384, 295, binary, binary
    yield "unicode", 159, 7, 6, unicode, unicode
    yield "bytes", 192, 5, 5, byte_keys, byte_keys
    yield "integers", 131, 29, 13, huge, huge
    yield "collisions", 385, 23, 11, collide, collide
    yield "false", 77, 21, len(FALSE_VALUES), symbols, binary
    for n in (15, 16, 17, 63, 64, 65, 255, 256, 257, 4095, 4096, 4097):
        yield "boundary", n, n-2, n//4, binary, numbers
    yield "limit", 131072, 41, 13, numbers, symbols


def tests(run):
    issues = {}

    for name, n, r, k, encode, make_key in examples():
        values = tuple(map(encode, range(r)))
        keys = tuple(map(make_key, range(k)))
        transform = {x: keys[i % k] for i, x in enumerate(values)}
        replies = {x: FALSE_VALUES[i] if name == "false" else (i*3-95, x) for i, x in enumerate(keys)}
        if name == "uneven":
            items = values[:1] * (n-r) + values[::-1]
        else:
            items = tuple(values[i % r] for i in range(n))
            if name != "late":
                items = items[1::2] + items[::2]
        failure = probe(run, items, transform, replies)
        if failure:
            issues.setdefault(name, failure)
    return issues


def inspect(path, expected):
    raw = path.read_bytes()
    p.need(p.digest(raw) == expected, "probe source changed")
    issue = structural(raw)
    if issue:
        return issue
    image = ex.source(path, expected)
    try:
        with ex.module(image, "candidate") as candidate:
            return tests(candidate.run) or "ok"
    except (Exception, SystemExit):
        return "load"


def collect(lock, entries, runtime, progress=True):
    slots = {}
    for code in p.CODES:
        status = p.excluded(lock, code)
        if status is None:
            status = inspect(entries / code / "candidate.py", lock["submissions"][code]["candidate.py"])
        if progress and status != "ok":
            print(code, status)
        slots[code] = status
    record = dict(stage="probes", source=p.mark(lock), runtime=runtime, slots=slots)
    p.validate_probes(record, lock)
    return record
