"""Accelerate one batch of pure calculations without training or external state."""

__all__ = ("map_once", "map_bundled", "map_stages", "map_stages_bundled")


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


def map_stages_bundled(prepare, finish, items):
    """Use the wheel's native backend for the map_stages contract."""
    try:
        from ._fused import map_stages as run
    except ModuleNotFoundError as error:
        _unavailable(error)
    return run(prepare, finish, items)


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


def map_stages(prepare, finish, items):
    """Return a tuple of finish(prepare(item)) in input order, with local reuse.

    Both functions must be pure, independent of identity and produce immutable
    values. Equal plain ints, strings or bytes of the same type may share the
    whole calculation as inputs or just the final step as intermediate values.
    Each table retains at most 4,096 keys and lasts only for this call.
    """
    if type(items) is not tuple:
        raise TypeError("items must be a plain tuple")
    if not callable(prepare) or not callable(finish):
        raise TypeError("expected two callables")
    try:
        if len(items) < 2:
            return (finish(prepare(items[0])),) if items else ()

        # Check the ends for changing traffic and the interior for repetition.
        # The intermediate table remains active even for all-unique inputs.
        raw_type = None
        initial = type(items[0])
        if initial is int or initial is str or initial is bytes:
            sample = items
            if len(items) > 64:
                stride = (len(items) + 31) // 32
                sample = items[:16] + items[16:-16:stride] + items[-16:]
            if all(type(x) is initial for x in sample) and len(set(sample)) < len(sample):
                raw_type = initial

        raw, done = {}, {}
        missing = object()
        result = []
        for item in items:
            # Check unsampled values too, including bool and subclasses.
            remember = raw_type is not None and type(item) is raw_type
            if remember:
                answer = raw.get(item, missing)
                if answer is not missing:
                    result.append(answer)
                    continue
            mid = prepare(item)
            kind = type(mid)
            if kind is int or kind is str or kind is bytes:
                # Keep equal-hash bytes and text apart under Python's -bb.
                key = (mid,) if kind is bytes else mid
                answer = done.get(key, missing)
                if answer is missing:
                    answer = finish(mid)
                    if len(done) == 4096:
                        done.clear()
                    done[key] = answer
            else:
                answer = finish(mid)
            if remember:
                if len(raw) == 4096:
                    raw.clear()
                raw[item] = answer
            result.append(answer)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
    return tuple(result)
