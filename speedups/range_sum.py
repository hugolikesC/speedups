"""Compute an exact integer sum over dependent, nonnegative affine ranges.

This reader accepts a small expression language, without executing the input.
The number of operations depends on the written expression and its degree.
See docs/range-sums.md for examples and input limits.
"""

from ._power_sums import _solve

__all__ = ("range_sum",)


def _read(source, params):
    if type(source) is not str or type(params) is not dict:
        raise TypeError("expected a source string and a plain dictionary")
    if not (0 < len(source) <= 1024 and source.isascii() and source.isprintable()) or "#" in source:
        raise ValueError("expected one printable ASCII line of at most 1024 characters")
    if len(params) > 64:
        raise ValueError("at most 64 parameters")
    for name, number in params.items():
        if (type(name) is not str or not 1 <= len(name) <= 1024 or not name.isascii()
                or not name.isidentifier() or not name[0].isalpha() or name in ("sum", "range")):
            raise ValueError("expected ASCII parameter names starting with a letter")
        if type(number) is not int or not -10**6 <= number <= 10**15:
            raise ValueError("expected plain integer parameters within range")

    import ast
    try:
        root = ast.parse(source.strip(), mode="eval").body
    except (SyntaxError, RecursionError, ValueError) as exc:
        raise ValueError("invalid sum expression") from exc

    def arg(node, function):
        if (not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name)
                or node.func.id != function or len(node.args) != 1 or node.keywords):
            raise ValueError(f"expected {function} with a single positional argument")
        return node.args[0]

    gen = arg(root, "sum")
    if not isinstance(gen, ast.GeneratorExp) or not 1 <= len(gen.generators) <= 5:
        raise ValueError("expected one to five loops")
    positions = {}
    used = set()

    def number(node):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return node.value
        if isinstance(node, ast.Name) and node.id in params:
            used.add(node.id)
            return params[node.id]
        raise ValueError("unknown parameter or non-integer literal")

    def stop(node, row, depth=1, coefficient=1):
        if depth > 24:
            raise ValueError("range bound too deep")
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Add):
                stop(node.left, row, depth + 1, coefficient)
                stop(node.right, row, depth + 1, coefficient)
                return
            if isinstance(node.op, ast.Mult):
                factor = number(node.left)
                if not 0 <= factor <= 8:
                    raise ValueError("expected a constant factor from zero to eight")
                stop(node.right, row, depth + 1, coefficient * factor)
                return
        if isinstance(node, ast.Name) and node.id in positions:
            i = positions[node.id] + 1
            row[i] += coefficient
            if row[i] > 8:
                raise ValueError("range coefficient too large")
        else:
            n = number(node)
            if not 0 <= n <= 10**15 or row[0] + coefficient * n > 10**15:
                raise ValueError("expected a nonnegative stop with offset at most 10**15")
            row[0] += coefficient * n

    bounds = []
    for i, clause in enumerate(gen.generators):
        if clause.ifs or clause.is_async or not isinstance(clause.target, ast.Name):
            raise ValueError("expected a simple unfiltered loop")
        name = clause.target.id
        if (not name[0].isalpha() or name in positions or name in params
                or name in ("range", "sum")):
            raise ValueError("expected distinct index names starting with a letter")
        row = [0] * (i + 1)
        stop(arg(clause.iter, "range"), row)
        bounds.append(tuple(row))
        positions[name] = i

    symbols = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*"}
    available = 63

    def formula(node, depth):
        nonlocal available
        available -= 1
        if depth > 24 or available < 0:
            raise ValueError("expression too large")
        if isinstance(node, ast.Name) and node.id in positions:
            return ("var", positions[node.id]), 1
        if isinstance(node, ast.BinOp) and type(node.op) in symbols:
            op = symbols[type(node.op)]
            left, a = formula(node.left, depth + 1)
            right, b = formula(node.right, depth + 1)
            return (op, left, right), a + b if op == "*" else max(a, b)
        if (isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub)
                and isinstance(node.operand, ast.Constant)):
            value = -number(node.operand)
        else:
            value = number(node)
        if not -10**6 <= value <= 10**6:
            raise ValueError("formula constants must be within one million of zero")
        return value, 0

    expr, degree = formula(gen.elt, 1)
    if degree + len(bounds) > 10:
        raise ValueError("sum of formula degree and loop count exceeds ten")
    if len(used) != len(params):
        raise ValueError("unused parameters")
    return tuple(bounds), expr


def range_sum(source, params):
    """Return one exact total over zero-based nested ranges without enumerating."""
    return _solve(*_read(source, params))
