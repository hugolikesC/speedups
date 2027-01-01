"""Exact charges chosen by comparing two rounded schedules."""

_EMPTY = (0,)*10
_LIMIT = 10**15


def _validate(n, left, relation, right, yes, no):
    if type(n) is not int or type(relation) is not str:
        raise TypeError("use a plain integer length and a plain relation string")
    if not 0 <= n <= _LIMIT:
        raise ValueError("length must be in 0..10**15")
    if relation not in ("<", "<=", "==", "!=", ">=", ">"):
        raise ValueError("choose an ordinary integer comparison")
    for line in (left, right):
        if type(line) is not tuple:
            raise TypeError("lines must be plain tuples")
        if len(line) != 3:
            raise ValueError("expected a slope, offset and divisor")
        a, b, d = line
        if type(a) is not int or type(b) is not int or type(d) is not int:
            raise TypeError("line parameters must be plain integers")
        if abs(a) > _LIMIT or abs(b) > _LIMIT or not 1 <= d <= _LIMIT:
            raise ValueError("use signed line parameters within 10**15 and a positive divisor up to 10**15")
    for c in (yes, no):
        if type(c) is not tuple:
            raise TypeError("weights must be plain tuples")
        if len(c) != 10:
            raise ValueError("expected ten coefficients")
        for v in c:
            if type(v) is not int:
                raise TypeError("weights must be plain integers")
            if abs(v) > 10**6:
                raise ValueError("coefficient magnitude exceeds one million")


def paired_sum(n, left, relation, right, yes, no=_EMPTY):
    """Use the first charge when floor(left) compares true with floor(right)."""
    _validate(n, left, relation, right, yes, no)
    return _calculate(n, left, relation, right, yes, no)


def _calculate(n, left, relation, right, yes, no):
    from .rounded import _solve as cubic
    from ._quartic import solve as fourth
    from ._paired import solve
    return solve(n, left, relation, right, yes, no, cubic, fourth)
