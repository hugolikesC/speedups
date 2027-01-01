# Only try a single parameter bound after the cheaper spread check.
# As in _short, success only selects the supplied Python function.


def _plain(x, y, n):
    total = 0
    for i in range(n):
        total += i
    return total


def _after(x, y, n):
    total = 0
    state = x
    for i in range(n):
        total += state
    return total


def _before(x, y, n):
    state = x
    total = 0
    for i in range(n):
        total += state
    return total


def _count_rules():
    """Recognise three short prefixes up to the first FOR_ITER."""
    rules = {}
    if _FOR is None:
        return rules
    # Each probe loads argument 2 as its only bound. Its accumulator
    # and optional state are locals 3 and 4. Check the actual layout.
    for fn, locals_count in ((_plain, 1), (_after, 2), (_before, 2)):
        raw = fn.__code__.co_code
        ops, operands = raw[::2], raw[1::2]
        if ops.count(_FOR) != 1:
            return {}
        end = ops.index(_FOR)
        prefix = operands[:end]
        if any(prefix.count(i) != 1 for i in range(2, 3+locals_count)):
            return {}
        stores = tuple(prefix.index(i) for i in range(3, 3+locals_count))
        slot = prefix.index(2)
        begin = max(stores) + 1
        if not begin < slot < end:
            return {}
        # Keep every operand after initialisation except the argument
        # number itself. This includes the name and the arity of the call.
        rules[ops[:end+1]] = (stores, slot, begin, prefix[begin:slot], prefix[slot+1:])
    return rules


_COUNTS = _count_rules()
del _plain, _before, _after, _count_rules


def _small_count(fn, args, kwargs):
    if _FOR is None or not _COUNTS or kwargs:
        return False
    code = fn.__code__
    if (code.co_names not in (("range",), ("range", "min")) or code.co_freevars
            or code.co_cellvars or code.co_kwonlyargcount or code.co_flags & 12
            or not 0 < len(args) == code.co_argcount <= 62 or len(code.co_code) > 8192):
        return False
    raw = code.co_code
    ops = raw[::2]
    if ops.count(_FOR) != 1:
        return False
    end = ops.index(_FOR)
    rule = _COUNTS.get(ops[:end+1])
    if rule is None:
        return False
    stores, slot, begin, left, right = rule
    for local in stores:
        if raw[2*local+1] < len(args):
            return False
    if (raw[2*begin+1:2*slot:2] != left or
            raw[2*slot+3:2*end:2] != right):
        return False
    index = raw[2*slot+1]
    return index < len(args) and type(args[index]) is int and args[index] <= 384
