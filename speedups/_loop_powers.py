"""Exact low-degree power sums for an already checked Python loop.

The public formula reader keeps its own limits. This reader accepts only
the normalised sum that _Loop constructed, with no tests or rounding.
"""
from math import comb

from ._loop_plan import _require, ast

_DEGREE = 12
_BITS = 2048


def _put(terms, i, j, value):
    # At most (12+1)*(12+2)/2 distinct monomials at any point. Check
    # intermediate results too, even when a later term would cancel one.
    _require(i+j <= _DEGREE and value.bit_length() <= _BITS)
    if value:
        terms[i,j] = value
    else:
        terms.pop((i,j), None)


def _product(a, b):
    out = {}
    for (i,j), x in a.items():
        for (r,s), y in b.items():
            k, l = i+r, j+s
            _put(out, k, l, out.get((k,l), 0) + x*y)
    return out


def _expand(node, params, axes):
    if isinstance(node, ast.Name):
        if node.id in axes:
            return {(1,0) if node.id == "x" else (0,1): 1}
        _require(node.id in params)
        value = params[node.id]
    elif isinstance(node, ast.Constant):
        value = node.value
    elif isinstance(node, ast.UnaryOp):
        _require(isinstance(node.op, (ast.UAdd, ast.USub)))
        part = _expand(node.operand, params, axes)
        return part if isinstance(node.op, ast.UAdd) else {k:-v for k,v in part.items()}
    else:
        _require(isinstance(node, ast.BinOp))
        a = _expand(node.left, params, axes)
        if isinstance(node.op, ast.Pow):
            power = node.right
            _require(isinstance(power, ast.Constant) and type(power.value) is int
                     and power.value in (2,3))
            square = _product(a,a)
            return square if power.value == 2 else _product(square,a)
        _require(isinstance(node.op, (ast.Add, ast.Sub, ast.Mult)))
        b = _expand(node.right, params, axes)
        if isinstance(node.op, ast.Mult):
            return _product(a,b)
        sign = 1 if isinstance(node.op, ast.Add) else -1
        for (i,j), item in b.items():
            _put(a, i, j, a.get((i,j),0) + sign*item)
        return a
    _require(type(value) is int and value.bit_length() <= _BITS)
    return {(0,0):value} if value else {}


def read(call, params):
    """Validate every operation before choosing the separate calculation."""
    _require(isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
             and call.func.id == "sum" and len(call.args) == 1 and not call.keywords)
    gen = call.args[0]
    _require(isinstance(gen, ast.GeneratorExp) and 1 <= len(gen.generators) <= 2)
    axes = "xy"[:len(gen.generators)]
    for axis, size, part in zip(axes, "nh", gen.generators):
        r = part.iter
        _require(not part.ifs and not part.is_async and isinstance(part.target, ast.Name)
                 and part.target.id == axis and isinstance(r, ast.Call)
                 and isinstance(r.func, ast.Name) and r.func.id == "range" and not r.keywords
                 and len(r.args) == 1 and isinstance(r.args[0], ast.Name) and r.args[0].id == size
                 and size in params and type(params[size]) is int and 0 <= params[size] <= 10**15)
    _require("x" not in params and "y" not in params)
    terms = _expand(gen.elt, params, axes)
    return "powers", (params["n"], params["h"] if axes == "xy" else 1,
                      terms, gen.elt, params)


def direct(call, params, reverse):
    """Choose powers early only when every old orientation is impossible.

    A unique monomial expansion of a pure polynomial must have degree
    at most three and weights of at most a million for the older reader.
    Anything ambiguous keeps its previous priority and all its checks.
    """
    original = None
    for mask in range(1 << len(reverse)):
        current = params
        if mask:
            current = params.copy()
            for bit,(axis,base,step) in enumerate(reverse):
                if mask & (1 << bit):
                    current["base"+axis] = base
                    current["step"+axis] = step
        try:
            request = read(call,current)
        except ValueError:
            return None
        terms = request[1][2]
        if all(i+j <= 3 and abs(v) <= 10**6 for (i,j),v in terms.items()):
            return None
        if not mask:
            original = request
    return original


def _sums(n, degree):
    # Summing (x+1)**(p+1) - x**(p+1) from 0 to n-1 gives n**(p+1).
    # The coefficient of x**p in that difference is p+1.
    values = [n]
    power = n
    for p in range(1, degree+1):
        power *= n
        lower = sum(comb(p+1,k)*v for k,v in enumerate(values))
        values.append((power-lower)//(p+1))
    return values


def _sample(node, params, x, y):
    # Walk the previously checked expression directly. Do not use the
    # monomial coefficients, a formula interpreter or executable source.
    if isinstance(node, ast.Name):
        if node.id == "x":
            return x
        if node.id == "y":
            return y
        return params[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.UnaryOp):
        a = _sample(node.operand, params, x, y)
        return a if isinstance(node.op, ast.UAdd) else -a
    a = _sample(node.left, params, x, y)
    b = _sample(node.right, params, x, y)
    if isinstance(node.op, ast.Mult):
        return a*b
    if isinstance(node.op, ast.Add):
        return a+b
    if isinstance(node.op, ast.Sub):
        return a-b
    _require(isinstance(node.op, ast.Pow))
    return a**b


def _differences(values, size):
    # Newton's forward formula and the sum of binomial coefficients.
    answer = 0
    for order in range(1, len(values)+1):
        answer += values[0]*comb(size,order)
        values = [b-a for a,b in zip(values,values[1:])]
    return answer


def evaluate(data, check):
    n, h, terms, node, params = data
    if not n or not h:
        return 0
    if check:
        # At most 13 by 13 samples. Use the full bound so a dropped
        # high-order coefficient in the fast evaluator cannot hide here.
        rows = []
        for x in range(min(n,_DEGREE+1)):
            row = [_sample(node,params,x,y) for y in range(min(h,_DEGREE+1))]
            rows.append(_differences(row,h))
        return _differences(rows,n)
    if not terms:
        return 0
    xs = _sums(n, max(i for i,j in terms))
    ys = _sums(h, max(j for i,j in terms))
    return sum(c * xs[i] * ys[j] for (i,j),c in terms.items())
