"""Opt in to exact first-call shortcuts for a small class of Python loops."""


def _plan(function):
    if type(function) is not type(accelerate):
        return None
    # Every supported reduction must actually load the built-in range.
    # Decline unrelated functions before importing the source reader.
    names = function.__code__.co_names
    if "range" not in names or any(name not in ("range", "sum", "len", "divmod", "min") for name in names):
        return None
    from ._loop_plan import analyse
    try:
        return analyse(function)
    except (OSError, ValueError, TypeError, SyntaxError, OverflowError, RecursionError):
        return None


def _evaluate(request, check=False):
    if request[0] in ("rate", "rounded", "paired", "grid"):
        from .formula import _apply
        return _apply(request, check)
    if request[0] in ("changes", "capacity", "serials", "clocks", "counters", "packs"):
        from ._series_totals import evaluate
        return evaluate(request, check)
    from ._loop_totals import evaluate
    return evaluate(request, check)


def accelerate(function, /):
    """Wrap a trusted Python function if its loop is understood.

    On unsupported code or arguments, call the unmodified function. Keep the
    optional wrapper local to this function. No global interpreter hooks or
    persistent cache are installed.
    """
    plan = _plan(function)
    if plan is None:
        return function
    from functools import wraps

    @wraps(function)
    def wrapped(*args, **kwargs):
        request = plan.prepare(function, args, kwargs)
        if request is None:
            return function(*args, **kwargs)
        return plan.initial + _evaluate(request)

    # Some Python versions copy the lazy annotation hook but omit an
    # already-resolved dictionary when the hook has been cleared.
    if getattr(function,"__annotate__",None) is None:
        wrapped.__annotations__ = function.__annotations__
    wrapped._speedups_loop = (wrapped, function, plan)
    return wrapped


def loop_method(function, /, *args, **kwargs):
    """Return the selected calculation or 'original', without running the loop."""
    if type(function) is not type(accelerate):
        return "original"
    item = function.__dict__.get("_speedups_loop")
    if type(item) is tuple and len(item) == 3 and item[0] is function:
        _, function, plan = item
    else:
        plan = _plan(function)
    if plan is not None:
        request = plan.prepare(function, args, kwargs)
        if request is not None:
            return request[0]
    return "original"
