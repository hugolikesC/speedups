"""Translate bounded integer expressions into short coefficient vectors.

Compile both sides of a price test, including temporaries. Restrict every
operand before multiplying and never evaluate source text or call input code.
"""
from ._loop_plan import ast, _COMPARE, _literal, _require


def _expression(node, available, tests):
    if isinstance(node, ast.Name):
        _require(node.id in available)
        return node.id
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        inner = _expression(node.operand, available, tests)
        return ("-", 0, inner) if isinstance(node.op, ast.USub) else inner
    if isinstance(node, ast.IfExp):
        test = node.test
        _require(tests is not None and not tests and isinstance(test, ast.Compare)
                 and len(test.ops) == 1 and type(test.ops[0]) in _COMPARE)
        delta = ("-", _expression(test.left, available, None),
                 _expression(test.comparators[0], available, None))
        tests.append((_COMPARE[type(test.ops[0])], delta))
        return ("if", _expression(node.body, available, None),
                _expression(node.orelse, available, None))
    if not isinstance(node, ast.BinOp):
        return _literal(node)
    a = _expression(node.left, available, tests)
    if isinstance(node.op, ast.Pow):
        power = _literal(node.right)
        _require(power in (2, 3))
        return ("**", a, power)
    op = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}.get(type(node.op))
    _require(op is not None)
    return (op, a, _expression(node.right, available, tests))


def translate(route):
    available = set(route.names) | {route.variable}
    if route.kind == "digits":
        route.term = _expression(route.term, available, None)
        return
    tests = []
    lines = []
    for key, value in route.lines:
        lines.append((key, _expression(value, available, tests)))
        available.add(key)
    route.term = _expression(route.term, available, tests)
    _require(len(tests) == 1)
    route.condition = tests[0]
    route.lines = tuple(lines)


def _combine(op, a, b):
    if op == "*":
        _require(len(a) + len(b) <= 5)
        out = [0] * (len(a) + len(b) - 1)
        for i, x in enumerate(a):
            for j, y in enumerate(b):
                out[i+j] += x * y
    else:
        out = list(a) + [0] * max(0, len(b) - len(a))
        for i, y in enumerate(b):
            out[i] += y if op == "+" else -y
    while len(out) > 1 and not out[-1]:
        out.pop()
    _require(all(x.bit_length() <= 256 for x in out))
    return tuple(out)


def _poly(expr, env, yes):
    if type(expr) is int:
        return (expr,)
    if type(expr) is str:
        return env[expr]
    op, a, b = expr
    if op == "if":
        return _poly(a if yes else b, env, yes)
    left = _poly(a, env, yes)
    if op == "**":
        square = _combine("*", left, left)
        return square if b == 2 else _combine("*", square, left)
    return _combine(op, left, _poly(b, env, yes))


def _cost(route, args, yes):
    env = {key: (value,) for key, value in args.items()}
    env[route.variable] = (0, 1)
    for key, expr in getattr(route, "lines", ()):
        env[key] = _poly(expr, env, yes)
    charge = _poly(route.term, env, yes)
    return tuple(route.sign * c for c in charge), env


def weights(route, args, base):
    charge, _ = _cost(route, args, True)
    values = []
    for digit in range(base):
        value = 0
        for c in reversed(charge):
            value = value * digit + c
        values.append(value)
    return tuple(values)


def _horner(coefficients):
    term = coefficients[-1]
    for value in reversed(coefficients[:-1]):
        term = ("+", ("*", term, "x"), value)
    return term


def price(route, args):
    yes, env = _cost(route, args, True)
    no, _ = _cost(route, args, False)
    op, delta = route.condition
    coefficients = _poly(delta, env, True)
    _require(len(coefficients) <= 3)
    c, b, a = coefficients + (0,) * (3 - len(coefficients))
    return "if", op, a, b, c, _horner(yes), _horner(no)
