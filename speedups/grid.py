"""Exact cubic totals over a rectangular grid clipped by linear inequalities."""
_LIMIT = 10**15


def _validate(width, height, rules, coefficients):
    if type(width) is not int or type(height) is not int:
        raise TypeError("dimensions must be plain integers")
    if not 0 <= width <= _LIMIT or not 0 <= height <= _LIMIT:
        raise ValueError("dimensions must be in 0..10**15")
    if type(rules) is not tuple or type(coefficients) is not tuple:
        raise TypeError("rules and weights must be plain tuples")
    if len(rules) > 48:
        raise ValueError("use at most 48 linear inequalities")
    for rule in rules:
        if type(rule) is not tuple:
            raise TypeError("use a plain tuple for each inequality")
        if len(rule) != 3:
            raise ValueError("each inequality takes three integers")
        u,v,w = rule
        if type(u) is not int or type(v) is not int or type(w) is not int:
            raise TypeError("rule parameters must be plain integers")
        if abs(u) > _LIMIT or abs(v) > _LIMIT or abs(w) > 10**30:
            raise ValueError("rule magnitude limit exceeded")
    if len(coefficients) != 10:
        raise ValueError("expected ten coefficients")
    for value in coefficients:
        if type(value) is not int:
            raise TypeError("weights must be plain integers")
        if abs(value) > 10**6:
            raise ValueError("coefficient magnitude exceeds one million")


def _fourth(n, a, b, d, weights):
    from .rounded import _solve
    from ._quartic import solve
    return solve(n, a, b, d, weights, _solve)


def _calculate(width, height, rules, coefficients):
    from ._grid import solve
    return solve(width, height, rules, coefficients, _fourth)


def grid_sum(width, height, rules, coefficients):
    """Add a cubic over integer points satisfying every u*x + v*y <= w."""
    _validate(width, height, rules, coefficients)
    return _calculate(width, height, rules, coefficients)
