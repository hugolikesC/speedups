"""Accelerate one batch of pure calculations without training or external state."""

__all__ = ("map_once", "map_bundled")


def _unavailable(error):
    # A dependency inside a broken extension must keep its own diagnosis.
    if error.name != __package__ + "._fused":
        raise error
    raise ImportError("install the matching native speedups-lab wheel or use "
                      "map_once and Accelerator() for portable execution") from error


def map_bundled(function, items):
    """Run the wheel's optional native implementation of the map_once contract."""
    try:
        from ._fused import map_once as run
    except ModuleNotFoundError as error:
        _unavailable(error)
    return run(function, items)


class _Bundled:
    """Integer binding only. Keep build helpers off the first-job path."""

    __slots__ = ("program",)
    bounds = top = words = queries = rows = objects = edits = None

    def __init__(self):
        try:
            from ._fused import first
        except ModuleNotFoundError as error:
            _unavailable(error)
        from . import _fused

        def program(*args, **kwargs):
            # Only a continuing stream needs the stateful program wrapper.
            from .fastprogram import _factory
            return _factory(_fused)(*args, **kwargs)

        program.first = first
        self.program = program


def _direct(function, items):
    result = tuple(map(function, items))
    if len(result) != len(items):
        raise RuntimeError("callback raised StopIteration")
    return result


def map_once(function, items):
    """Return the same values as tuple(map(function, items)) on a plain tuple.

    The callback must be a pure function of each value, independent of object
    identity, and return immutable answers. Duplicate calls may be omitted.
    Equal plain ints, strings or bytes may share results within this call.
    There is no state or preparation between calls.
    """
    if type(items) is not tuple:
        raise TypeError("items must be a plain tuple")
    if not callable(function):
        raise TypeError("expected a callable")
    n = len(items)
    if n < 32:
        return _direct(function, items)
    kind = type(items[0])
    if kind is not str and kind is not int and kind is not bytes:
        return _direct(function, items)

    # Inspect values only. Never execute the application to estimate its cost.
    sample = items[:min(512, 32 + n // 16)]
    for item in sample:
        if type(item) is not kind:
            return _direct(function, items)
    if len(set(sample)) * 4 > 3 * len(sample):
        return _direct(function, items)

    # Equality of mixed numeric types, subclasses or arbitrary objects is
    # insufficient for substituting one input for another. Check before reuse.
    for item in items:
        if type(item) is not kind:
            return _direct(function, items)

    # A repetitive prefix can be followed by millions of different values.
    # Limit retained calls even then. No user result doubles as a sentinel.
    values = dict.fromkeys(items[:4096])
    try:
        for item in values:
            values[item] = function(item)
        if n <= 4096:
            return tuple(map(values.__getitem__, items))
        output = list(map(values.__getitem__, items[:4096]))
        for start in range(4096, n, 4096):
            block = items[start:start + 4096]
            try:
                reply = tuple(map(values.__getitem__, block))
            except KeyError:
                # This lookup never invokes user code. Evaluate new values below.
                pass
            else:
                output.extend(reply)
                continue
            keys = dict.fromkeys(block)
            if len(values) + len(keys) > 4096:
                values.clear()
            for item in keys:
                if item not in values:
                    values[item] = function(item)
            output.extend(map(values.__getitem__, block))
        return tuple(output)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
