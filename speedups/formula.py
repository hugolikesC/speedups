"""Choose an exact first-call calculation from a short sum expression."""


def sum_formula(source, params):
    """Sum a bounded integer formula without executing the supplied expression."""
    return _apply(_read(source, params))


def _apply(request, check=False):
    kind, args = request
    if check:
        if kind == "rounded":
            from ._rounded_check import oracle
        elif kind == "rate":
            from ._piecewise_check import oracle
        elif kind == "paired":
            from ._paired_check import oracle
        elif kind == "grid":
            from ._grid_check import oracle
        else:
            raise ValueError("unknown calculation")
        return oracle(*args)
    if kind == "rounded":
        from .rounded import _solve
        return _solve(*args)
    if kind == "rate":
        from .piecewise import _solve
        return _solve(*args)
    if kind == "paired":
        from .paired import _calculate
        return _calculate(*args)
    if kind == "grid":
        from .grid import _calculate
        return _calculate(*args)
    raise ValueError("unknown calculation")


def _read(source, params):
    from ._formula_common import clean
    from ._formula_fast import read
    source = clean(source, params)
    value = read(source, params)
    if value is None:
        from ._formula_reference import read as reference
        return reference(source, params)
    return value
