"""Deterministic conformance examples for reviewed entries. This is not a sandbox."""
import ast
from probes import probe

import execution as ex
import protocol as p

ALLOWED = ("functools", "itertools", "operator")
BANNED = {"eval", "exec", "compile", "globals", "locals", "vars", "dir", "getattr", "setattr",
          "delattr", "__import__", "open", "id", "print", "input", "breakpoint"}


def structural(raw):
    if len(raw.splitlines()) > 105:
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
    if (len(runs) != 1 or len(runs[0].args + runs[0].posonlyargs) != 3 or runs[0].vararg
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


def inspect(path, expected):
    raw = path.read_bytes()
    p.need(p.digest(raw) == expected, "changed probe source")
    issue = structural(raw)
    if issue:
        return issue
    compiled = ex.source(path, expected)
    try:
        with ex.module(compiled, "candidate") as candidate:
            return {k: v for k, v in probe(candidate.run).items() if v is not None} or "ok"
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
