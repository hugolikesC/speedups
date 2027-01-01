"""An early return to the original function, never a shortcut authorisation.

Research prototype for positional calls to trusted, ordinary Python functions.
Only the released planner can replace a loop by an arithmetic calculation.
"""
from sys import implementation, version_info


def _line(x, n, s):
    total = 0
    for i in range(x, x + n, s):
        total += i
    return total


def _drop(x, n):
    return range(x, x - n, -1)


def _rise(x, n):
    return range(x, x + n, 1)


def _unit(x, n):
    return range(x, x + n)


def _pairs(x, n, s, y, m, t):
    return sum(i + j for i in range(x, x + n, s) for j in range(y, y + m, t))


_CODE = type(_line.__code__)
_VERSION = version_info[:2]
_ENABLED = implementation.name == "cpython" and (3, 10) <= _VERSION <= (3, 15)


def _layout():
    # Read the runtime's own ordinary instructions, including its cache spacing.
    # Nothing is compiled, patched or instrumented here.
    line = _line.__code__
    ops = line.co_code[::2]
    nested = next(c for c in _pairs.__code__.co_consts if type(c) is _CODE)
    raw = _drop.__code__.co_code
    global_op = next(x for x in raw[0 if _VERSION == (3, 10) else 2::2] if x)
    pos = ops.index(global_op)
    if pos < 2 or ops.count(global_op) != 1:
        raise ValueError
    store = ops[pos-1]
    first = next(i for i in range(pos+1, len(ops)) if ops[i])
    packed = _VERSION >= (3, 13)
    op = first + (2 if packed else 3)
    stride = next(i for i in range(op+1, len(ops)) if ops[i])
    call = next(i for i in range(stride+1, len(ops)) if ops[i])
    tail = ops.index(store, call)
    loop = next(i for i in range(tail-1, call, -1) if ops[i])
    if ops.count(ops[loop]) != 1 or nested.co_code[::2].count(ops[loop]) != 2:
        raise ValueError
    generator = _pairs.__code__.co_code
    genpos = generator[::2].index(global_op, generator[::2].index(global_op)+1)
    inside = nested.co_code[::2]
    g = inside.index(global_op)
    slot = g + first - pos
    if not (inside[slot] == inside[slot+1] == inside[slot+2]):
        raise ValueError
    step = stride-pos
    neg = raw[::2].index(global_op)
    one = _rise.__code__.co_code
    unit = _unit.__code__.co_code
    end = unit[::2].index(global_op) + step
    if unit[2*end:2*end+2] != bytes((ops[call], 2)):
        raise ValueError
    return (global_op, line.co_code[2*pos+1], generator[2*genpos+1],
            ops[:pos], store, ops[loop], first-pos, packed, ops[first], ops[stride],
            inside[slot], line.co_code[2*op:2*op+2], raw[2*(neg+op-pos):2*(neg+op-pos)+2],
            stride-op, ops[call], raw[2*(neg+step):2*(neg+step)+2],
            one[2*(neg+step):2*(neg+step)+2])


if _ENABLED:
    try:
        (_GLOBAL, _RANGE, _INNER, _PREFIX, _STORE, _FOR, _OFFSET, _PACKED, _HEAD,
         _ARG, _CELL, _ADD, _SUB, _GAP, _CALL, _DOWN, _UP) = _layout()
        _TWO, _THREE = bytes((_CALL, 2)), bytes((_CALL, 3))
    except (ValueError, IndexError, StopIteration):
        _ENABLED = False


def _length(code, ops, g, values, *, cells=False, generator=False):
    raw = code.co_code
    if raw[2*g+1] != (_INNER if generator else _RANGE):
        return -1
    p = g + _OFFSET
    slot = _CELL if cells else _ARG
    if _PACKED and not cells:
        if ops[p] != _HEAD:
            return -1
        first, left = divmod(raw[2*p+1], 16)
        p += 1
    else:
        if ops[p] != slot or ops[p+1] != slot:
            return -1
        first, left = raw[2*p+1], raw[2*p+3]
        p += 2
    shift = code.co_nlocals if cells and _VERSION >= (3, 11) else 0
    if first < shift or left < shift:
        return -1
    # Both forms begin with two parameter loads. A third load
    # followed by + or - is a relative stop, otherwise expect the
    # step or the call itself. Never interpret the loop body.
    operation = raw[2*p+2:2*p+4]
    if ops[p] == slot and operation in (_ADD, _SUB):
        right = raw[2*p+1]
        if operation == _ADD and right == first:
            left, right = right, left
        if left != first or right < shift:
            return -1
        span = values[right-shift]
        if operation == _SUB:
            span = -span
        p += 1 + _GAP
    else:
        span = values[left-shift] - values[first-shift]
    unit = raw[2*p:2*p+2]
    if unit == _TWO:
        step = 1
    else:
        if raw[2*p+2:2*p+4] != _THREE:
            return -1
        if ops[p] == slot and unit[1] >= shift:
            step = values[unit[1]-shift]
        elif _VERSION < (3, 15) and ops[p] == _DOWN[0]:
            # Up to 3.14 the -1 probe uses a constant-pool slot. Its
            # number depends on earlier constants in the target function.
            step = code.co_consts[unit[1]]
            if type(step) is not int or not -10**15 <= step <= 10**15:
                return -1
        elif unit in (_UP, _DOWN):
            step = 1 if unit == _UP else -1
        else:
            return -1
    return len(range(0, span, step)) if step else -1


def tiny(fn, args):
    """Predict a small counted loop. Unsupported inputs go to the usual reader."""
    if not _ENABLED or type(fn) is not type(_line) or type(args) is not tuple:
        return False
    code = fn.__code__
    if (len(args) != code.co_argcount or len(args) > 62 or code.co_kwonlyargcount
            or code.co_freevars or len(code.co_consts) > 255 or code.co_nlocals > 255
            or len(code.co_code) > 8192 or code.co_flags & 12):
        return False
    generator = code.co_names == ("sum", "range")
    if not generator and code.co_names != ("range",):
        return False
    for value in args:
        if type(value) is not int or not -10**15 <= value <= 10**15:
            return False
    ops = code.co_code[::2]
    try:
        g = ops.index(_GLOBAL)
        if generator:
            g = ops.index(_GLOBAL, g+1)
            if ops.count(_GLOBAL) != 2 or _FOR in ops or _STORE in ops[:g]:
                return False
        elif (g != len(_PREFIX) or not ops.startswith(_PREFIX) or code.co_cellvars
                or code.co_code[2*g-1] < len(args)):
            return False
        outer = _length(code, ops, g, args, generator=generator)
        if not 0 <= outer <= 384:
            return False
        if generator:
            nested, = (c for c in code.co_consts if type(c) is _CODE)
            if nested.co_name != "<genexpr>" or nested.co_cellvars or len(nested.co_code) > 8192:
                return False
            ops = nested.co_code[::2]
            if not nested.co_names:
                return ops.count(_FOR) == 1
            if (nested.co_names != ("range",) or ops.count(_GLOBAL) != 1
                    or ops.count(_FOR) != 2 or len(nested.co_consts) > 255):
                return False
            positions = code.co_varnames[:len(args)]
            values = tuple(args[positions.index(name)] for name in nested.co_freevars)
            inner = _length(nested, ops, ops.index(_GLOBAL), values, cells=True)
        else:
            count = ops.count(_GLOBAL)
            if count != ops.count(_FOR):
                return False
            if count == 1:
                return True
            if count != 2:
                return False
            second = ops.index(_GLOBAL, g+1)
            if ops[second-1] != _STORE or code.co_code[2*second-1] < len(args):
                return False
            inner = _length(code, ops, second, args)
        return inner >= 0 and outer*inner <= 384
    except (ValueError, IndexError, OverflowError):
        return False


def attempt(engine, fn, /, *args, **kwargs):
    if not kwargs and tiny(fn, args):
        return fn(*args)
    return engine.run_loop(fn, *args, **kwargs)
