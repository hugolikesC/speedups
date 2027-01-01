"""Read a bounded sum with one rounded affine quantity as data."""
import ast
import keyword

from ._conditional import _RESERVED, _call, _name
from .rounded import _validate

# Sparse polynomials in x and y. A pair is the exponent of each variable.
_ZERO = (0, 0)
_X = (1, 0)
_Y = (0, 1)
_POWERS = tuple((degree-j, j) for degree in range(4) for j in range(degree+1))
_BOUND = 10**15


def _trim(poly):
    out = {}
    for k, v in poly.items():
        if abs(v) > 10**60:
            raise ValueError("intermediate coefficient too large")
        if v:
            out[k] = v
    return out


def _product(left, right):
    out = {}
    for (i, j), a in left.items():
        for (p, q), b in right.items():
            if i+j+p+q > 3:
                raise ValueError("polynomial degree exceeds three")
            key = i+p, j+q
            out[key] = out.get(key, 0) + a*b
    return _trim(out)


def read(source, params):
    """Return the length, signed slope, intercept, divisor and ten coefficients."""
    if type(source) is not str or type(params) is not dict:
        raise TypeError("expected a plain expression string and parameter dictionary")
    if not 1 <= len(source) <= 1024 or not source.isascii():
        raise ValueError("use at most 1024 ASCII characters")
    if any(not (ch.isalnum() or ch in "_ ()+-*/") for ch in source):
        raise ValueError("unexpected character in sum")
    if not 1 <= len(params) <= 64:
        raise ValueError("expected 1 to 64 parameters")
    for key, value in params.items():
        if type(key) is not str or type(value) is not int:
            raise TypeError("use plain parameter names and integer values")
        if (not 1 <= len(key) <= 1024 or not key.isascii() or not key[0].isalpha()
                or not key.isidentifier() or keyword.iskeyword(key) or key == "x" or key in _RESERVED):
            raise ValueError("invalid parameter name")
        if abs(value) > _BOUND:
            raise ValueError("parameter exceeds 10**15 in magnitude")
    if "n" not in params:
        raise ValueError("missing n")
    source = source.strip(" ")
    try:
        root = ast.parse(source, mode="eval").body
    except (SyntaxError, ValueError, RecursionError):
        raise ValueError("invalid sum syntax") from None
    if not _call(root, "sum") or not isinstance(root.args[0], ast.GeneratorExp):
        raise ValueError("expected a sum over x")
    gen = root.args[0]
    if len(gen.generators) != 1:
        raise ValueError("expected exactly one range")
    loop = gen.generators[0]
    if (loop.ifs or loop.is_async or not _name(loop.target, "x") or
            not _call(loop.iter, "range") or not _name(loop.iter.args[0], "n")):
        raise ValueError("expected for x in range(n)")

    used = {"n"}
    line = None
    count = 0

    def literal(node):
        if not isinstance(node, ast.Constant) or type(node.value) is not int:
            raise ValueError("expected a decimal literal")
        raw = source[node.col_offset:node.end_col_offset]
        if not raw.isdecimal() or (len(raw) > 1 and raw.startswith("0")) or node.value > _BOUND:
            raise ValueError("use decimal literals up to 10**15 without leading zeros")
        return node.value

    def poly(node, depth=1, inside=False):
        nonlocal count, line
        count += 1
        if depth > 24 or count > 191:
            raise ValueError("sum exceeds depth 24 or 191 expression nodes")
        if isinstance(node, ast.Name):
            if node.id == "x":
                return {_X: 1}
            if node.id == "n" or node.id not in params:
                raise ValueError("unknown or misplaced parameter")
            used.add(node.id)
            value = params[node.id]
            return {_ZERO: value} if value else {}
        if isinstance(node, ast.Constant):
            value = literal(node)
            return {_ZERO: value} if value else {}
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            values = poly(node.operand, depth+1, inside)
            return values if isinstance(node.op, ast.UAdd) else {k: -v for k, v in values.items()}
        if not isinstance(node, ast.BinOp):
            raise ValueError("unexpected expression")
        if isinstance(node.op, ast.FloorDiv):
            if inside:
                raise ValueError("nested floor division")
            numerator = poly(node.left, depth+1, True)
            divisor = poly(node.right, depth+1, True)
            if numerator.keys() - {_ZERO, _X} or divisor.keys() != {_ZERO}:
                raise ValueError("expected an affine numerator and a positive constant divisor")
            coeffs = (numerator.get(_X, 0), numerator.get(_ZERO, 0), divisor[_ZERO])
            if coeffs[2] <= 0 or any(abs(v) > _BOUND for v in coeffs):
                raise ValueError("rounded line outside its supported bounds")
            if line is None:
                line = coeffs
            elif line != coeffs:
                # A positive change of units can scale both sides of //.
                a, b, d = line
                p, q, r = coeffs
                if a*r != p*d or b*r != q*d:
                    raise ValueError("use only one rounded line")
            return {_Y: 1}
        left = poly(node.left, depth+1, inside)
        if isinstance(node.op, ast.Pow):
            count += 1
            if depth == 24 or count > 191:
                raise ValueError("sum exceeds depth 24 or 191 expression nodes")
            exponent = literal(node.right)
            if exponent > 3:
                raise ValueError("use a literal exponent from zero to three")
            result = {_ZERO: 1}
            for _ in range(exponent):
                result = _product(result, left)
            return result
        right = poly(node.right, depth+1, inside)
        if isinstance(node.op, ast.Mult):
            return _product(left, right)
        if isinstance(node.op, (ast.Add, ast.Sub)):
            sign = 1 if isinstance(node.op, ast.Add) else -1
            for k, value in right.items():
                left[k] = left.get(k, 0) + sign*value
            return _trim(left)
        raise ValueError("use addition, subtraction, products, small powers or floor division")

    terms = poly(gen.elt)
    if line is None:
        raise ValueError("expected a rounded quantity")
    if len(used) != len(params):
        raise ValueError("unused parameter")
    args = (params["n"], *line, tuple(terms.get(k, 0) for k in _POWERS))
    _validate(*args)
    return args
