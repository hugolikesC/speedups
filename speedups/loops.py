"""Opt in to exact first-call shortcuts for a small class of Python loops."""


# CPython uses one two-byte code unit for each instruction and inline
# cache slot. Count FOR_ITER only in the normal, unspecialised co_code.
# On any other bytecode format, always use the full planner.
from sys import implementation as _implementation, version_info as _version
_FOR = {(3,10):93, (3,11):93, (3,12):93, (3,13):72, (3,14):70, (3,15):68}.get(
    _version[:2]) if _implementation.name == "cpython" else None
_IMPLICIT = 255 if _version[:2] >= (3,14) else 0


def _two_axes(n):
    for i in range(n):
        for j in range(n):
            pass


# Fail closed if the runtime uses a different instruction layout.
if _FOR is not None and _two_axes.__code__.co_code[::2].count(_FOR) != 2:
    _FOR = None
del _two_axes


def _short(fn, args, kwargs):
    """Prove no supported range can cross the 384-visit cutoff.

    A positive result only calls the original function. It never
    authorises a shortcut. Inspect plain metadata and exact types only.
    """
    if _FOR is None:
        return False
    code = fn.__code__
    if len(args) + len(kwargs) > 62 or len(code.co_consts) > 256 or len(code.co_code) > 8192:
        return False
    if kwargs or len(args) != code.co_argcount or code.co_kwonlyargcount:
        # A default that was not supplied may itself be a very long bound.
        # Include every default, even those shadowed by a call argument.
        positional, named = fn.__defaults__, fn.__kwdefaults__
        if positional is not None:
            if type(positional) is not tuple or len(positional) > 62:
                return False
            args += positional
        if named is not None:
            if type(named) is not dict or len(named) > 62:
                return False
            args += tuple(named.values())
        if kwargs:
            args += tuple(kwargs.values())
    # LOAD_SMALL_INT on CPython 3.14+ may omit 0..255 from co_consts.
    # Cover that entire interval even when no small literal is visible.
    low, high = 0, _IMPLICIT
    for x in args:
        t = type(x)
        if t is not int:
            # No accepted axis takes its bounds from a table entry.
            if t is tuple or t is list:
                continue
            return False
        if x > high:
            high = x
        elif x < low:
            low = x
        if high > 384 or low < -384 or high-low > 384:
            return False
    nested = False
    for value in code.co_consts:
        if type(value) is int:
            if value > high:
                high = value
            elif value < low:
                low = value
            if high > 384 or low < -384 or high-low > 384:
                return False
        elif type(value) is type(code):
            # A second range or the conversion of a serial to decimal
            # runs inside the generator and can use different bounds.
            if value.co_names or nested or value.co_name != "<genexpr>":
                return False
            nested = True
    if high-low <= 19:
        # The product of any two lengths is at most 361.
        return True
    if nested:
        return "sum" in code.co_names
    return code.co_code[::2].count(_FOR) == 1


def _plan(function, args=None, kwargs=None):
    if type(function) is not type(accelerate):
        return None
    # Every supported reduction must actually load the built-in range.
    # Decline unrelated functions before importing the source reader.
    names = function.__code__.co_names
    if "range" not in names or any(name not in ("range", "sum", "len", "divmod", "min") for name in names):
        return None
    if args is not None and _short(function, args, kwargs):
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
    if request[0] == "powers":
        from ._loop_powers import evaluate
        return evaluate(request[1], check)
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
