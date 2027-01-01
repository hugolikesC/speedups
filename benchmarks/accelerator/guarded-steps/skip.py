"""Run a trusted integer step many times. Skip only intervals proved on this call.

A state is a tuple of ordinary integers. A step takes its fields as positional
arguments and returns another such tuple. The function and its source must not
change during a call. See PROOF.md for the subset that can skip steps.
"""
__all__ = ("run_steps", "step_report", "StepLimit")

_BITS = 4096
_START = 256
_WINDOWS = (1, 4, 16, 64, 256, 1024)


class StepLimit(RuntimeError):
    """A remaining interval exceeds the ordinary step allowance.

    The fallback may decline the entire interval before exhausting the allowance.
    """


class _Decline(Exception):
    pass


def _need(ok):
    if not ok:
        raise _Decline


def _inspect(step, size):
    """Read a small function from a trusted file, without executing the file."""
    if type(step) is not type(run_steps):
        return False
    code = step.__code__
    if (code.co_argcount != size or code.co_kwonlyargcount or code.co_flags & 0x3ac
            or code.co_names or code.co_freevars or code.co_cellvars
            or step.__defaults__ is not None or len(code.co_code) > 8192
            or not code.co_filename.endswith(".py")):
        return False
    import os
    import stat
    try:
        import _ast as ast
    except ImportError:
        import ast
    cap = 524288
    path = code.co_filename
    info = os.stat(path)
    _need(stat.S_ISREG(info.st_mode) and 0 < info.st_size <= cap)
    with open(path, "rb") as f:
        raw = f.read(cap + 1)
    _need(len(raw) <= cap)
    tree = compile(raw, path, "exec", flags=ast.PyCF_ONLY_AST, dont_inherit=True)
    node, = [n for n in tree.body if isinstance(n, ast.FunctionDef)
             and n.name == code.co_name and n.lineno == code.co_firstlineno]
    _need(not node.decorator_list and not getattr(node, "type_params", ()))
    _need(not node.args.defaults and not node.args.kwonlyargs and not node.args.kwarg
          and not node.args.vararg)
    node.returns = None
    for arg in node.args.args + node.args.posonlyargs:
        arg.annotation = None
    ops = (ast.Add, ast.Sub, ast.Mult, ast.FloorDiv, ast.Mod)
    relations = (ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE)
    body = node.body
    if (body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
            and type(body[0].value.value) is str):
        body = body[1:]

    def value(n):
        if isinstance(n, ast.Name):
            return
        if isinstance(n, ast.Constant):
            _need(type(n.value) is int and n.value.bit_length() <= 256)
        elif isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            value(n.operand)
        elif isinstance(n, ast.BinOp) and isinstance(n.op, ops):
            value(n.left)
            value(n.right)
        elif isinstance(n, ast.IfExp):
            test(n.test)
            value(n.body)
            value(n.orelse)
        else:
            raise _Decline

    def test(n):
        if isinstance(n, ast.Compare):
            value(n.left)
            for op, term in zip(n.ops, n.comparators):
                _need(isinstance(op, relations))
                value(term)
        elif isinstance(n, ast.BoolOp) and isinstance(n.op, (ast.And, ast.Or)):
            for term in n.values:
                test(term)
        elif isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not):
            test(n.operand)
        else:
            value(n)

    def suite(nodes):
        for part in nodes:
            if isinstance(part, ast.If):
                test(part.test)
                suite(part.body)
                suite(part.orelse)
            elif isinstance(part, ast.Assign):
                _need(all(isinstance(t, ast.Name) for t in part.targets))
                value(part.value)
            elif isinstance(part, ast.AugAssign):
                _need(isinstance(part.target, ast.Name) and isinstance(part.op, ops))
                value(part.value)
            elif isinstance(part, ast.Return):
                _need(isinstance(part.value, ast.Tuple) and len(part.value.elts) == size)
                for term in part.value.elts:
                    value(term)
            elif not isinstance(part, ast.Pass):
                raise _Decline

    _need(body and isinstance(body[-1], ast.Return))
    suite(body)
    compiled = compile(ast.Module(body=[node], type_ignores=[]), path, "exec", dont_inherit=True)
    other, = [c for c in compiled.co_consts if type(c) is type(code)]
    for field in ("co_code", "co_names", "co_varnames", "co_freevars", "co_cellvars",
                  "co_argcount", "co_posonlyargcount", "co_kwonlyargcount", "co_stacksize",
                  "co_exceptiontable", "co_nlocals"):
        _need(getattr(code, field, None) == getattr(other, field, None))

    def same(a, b):
        if type(a) is not type(b):
            return False
        if type(a) is tuple:
            return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
        return type(a) in (int, str, type(None)) and a == b

    return same(code.co_consts, other.co_consts) and step.__code__ is code


def _eligible(step, size):
    try:
        return _inspect(step, size)
    except (_Decline, OSError, TypeError, ValueError, OverflowError, SyntaxError, RecursionError):
        return False


# Coefficients are forward differences at zero. An entry in slot k multiplies
# binomial(t,k). A scalar has just its constant coefficient.
def _trim(values):
    end = len(values)
    while end > 1 and values[end - 1] == 0:
        end -= 1
    return tuple(values[:end])


def _at(c, t):
    weight = 1
    total = c[0]
    for k in range(1, len(c)):
        weight = weight * (t + 1 - k) // k
        total += c[k] * weight
    return total


def _add(x, y):
    if len(x) < len(y):
        x, y = y, x
    result = list(x)
    for k, n in enumerate(y):
        result[k] += n
    return _trim(result)


def _scale(c, a):
    return tuple(a*x for x in c) if a else (0,)


def _mul(x, y):
    if len(y) == 1:
        return _scale(x, y[0])
    if len(x) == 1:
        return _scale(y, x[0])
    length = len(x) + len(y) - 1
    _need(length <= 9)
    values = [_at(x, i)*_at(y, i) for i in range(length)]
    out = []
    while values:
        out.append(values[0])
        values = [v-u for u, v in zip(values, values[1:])]
    return _trim(out)


def _shift(c):
    return tuple(a+b for a, b in zip(c, c[1:] + (0,)))


def _coeff(a):
    return (a,) if type(a) is int else a.c


def _poly(proof, c):
    _need(all(abs(v).bit_length() <= _BITS for v in c))
    return c[0] if len(c) == 1 else _Poly(proof, c)


class _Proof:
    __slots__ = ("blocks",)

    def __init__(self, limit):
        self.blocks = limit

    def nonnegative(self, c):
        """Restrict to a prefix on which the polynomial cannot be negative."""
        _need(c[0] >= 0)
        if len(c) == 1 or min(c[1:]) >= 0:
            return
        # Each binomial(t,k) is nonnegative and nondecreasing at integer t >= 0.
        # Ignoring positive higher terms gives a monotone lower bound.
        bound = (c[0],) + tuple(min(0, x) for x in c[1:])
        if _at(bound, self.blocks-1) >= 0:
            return
        low, high = 0, self.blocks-1
        while low+1 < high:
            mid = (low+high)//2
            if _at(bound, mid) >= 0:
                low = mid
            else:
                high = mid
        self.blocks = high
        _need(high > 1)


class _Poly:
    __slots__ = ("proof", "c")

    def __init__(self, proof, c):
        self.proof = proof
        self.c = c

    def __pos__(self):
        return self

    def __neg__(self):
        return _Poly(self.proof, _scale(self.c, -1))

    def __add__(self, other):
        return _poly(self.proof, _add(self.c, _coeff(other)))

    __radd__ = __add__

    def __sub__(self, other):
        return self + (-other)

    def __rsub__(self, other):
        return (-self) + other

    def __mul__(self, other):
        return _poly(self.proof, _mul(self.c, _coeff(other)))

    __rmul__ = __mul__

    def __bool__(self):
        # A nonconstant polynomial with a root here must not be treated as
        # identically zero. Declining is conservative even for repeated roots.
        sign = 1 if self.c[0] > 0 else -1
        self.proof.nonnegative(_add(_scale(self.c, sign), (-1,)))
        return True

    def __eq__(self, other):
        return not bool(self - other)

    def __ne__(self, other):
        return bool(self - other)

    def __ge__(self, other):
        diff = _coeff(self - other)
        if diff[0] >= 0:
            self.proof.nonnegative(diff)
            return True
        self.proof.nonnegative(_add(_scale(diff, -1), (-1,)))
        return False

    def __lt__(self, other):
        return not self >= other

    def __le__(self, other):
        return -self >= -other

    def __gt__(self, other):
        return not self <= other

    def __floordiv__(self, other):
        return _division(self.proof, self, other)[0]

    def __rfloordiv__(self, other):
        return _division(self.proof, other, self)[0]

    def __mod__(self, other):
        return _division(self.proof, self, other)[1]

    def __rmod__(self, other):
        return _division(self.proof, other, self)[1]


def _division(proof, a, b):
    x, y = _coeff(a), _coeff(b)
    _need(y[0] != 0)
    if len(y) == 1 and all(v % y[0] == 0 for v in x[1:]):
        return _poly(proof, tuple(v//y[0] for v in x)), x[0] % y[0]
    q = x[0] // y[0]
    r = a - q*b
    # Prove b keeps its sign and q remains the floor quotient. Multiplying
    # numerator and divisor by -1 reverses the sign of the remainder.
    sign = 1 if y[0] > 0 else -1
    _need(sign*r >= 0 and sign*(b-r) >= 1)
    return q, r


def _fit(history, p):
    """Infer a degree <= 4 curve through six p-spaced observations."""
    a, b, c, d, e, f = (history[-1-i*p] for i in range(6))
    result = []
    for u, v, w, x, y, z in zip(a, b, c, d, e, f):
        if u - 5*v + 10*w - 10*x + 5*y - z:
            return None
        d1 = u - v
        d2 = u - 2*v + w
        d3 = u - 3*v + 3*w - x
        d4 = u - 4*v + 6*w - 4*x + y
        # Convert backward differences at the current state to forward ones.
        result.append(_trim((u, d1+d2+d3+d4, d2+2*d3+3*d4, d3+3*d4, d4)))
    return result


def _ordinary(state, size):
    return (type(state) is tuple and len(state) == size
            and all(type(x) is int and x.bit_length() <= _BITS for x in state))


def _prove(step, curves, period, blocks, stats):
    # If the next block starts on the very same curve at argument t+1,
    # induction covers every block admitted by the comparisons in this call.
    proof = _Proof(blocks)
    try:
        values = tuple(_poly(proof, c) for c in curves)
        for _ in range(period):
            stats.probes += 1
            values = step(*values)
        if any(_coeff(v) != _shift(c) for v, c in zip(values, curves)):
            return None
        end = tuple(_at(c, proof.blocks) for c in curves)
        if _ordinary(end, len(curves)):
            return proof.blocks, end
    except (_Decline, ArithmeticError, UnboundLocalError):
        # The ordinary step will raise any real exception at its proper tick.
        pass
    return None


class _Work:
    __slots__ = ("ordinary", "probes", "skipped", "jumps")

    def __init__(self, record):
        self.ordinary = self.probes = self.skipped = 0
        self.jumps = [] if record else None

    def skip(self, p, blocks):
        if self.jumps is not None:
            self.jumps.append((self.ordinary+self.skipped, p, blocks))
        self.skipped += p*blocks


def _search(step, state, left, cap, work, probe_budget):
    """Sample up to five times the candidate period, returning on a proof."""
    history = [state]
    seen = {state: 0}
    previous = 0
    size = len(state)
    for horizon in _WINDOWS:
        # A cap can stop a discovery run but must not change its sample phase.
        end = min(horizon*5, left+len(history)-1)
        if end <= previous*5:
            break
        for i in range(len(history), end+1):
            if work.ordinary >= cap:
                raise StepLimit("ordinary step budget exhausted during discovery")
            state = step(*state)
            work.ordinary += 1
            left -= 1
            if not _ordinary(state, size):
                return False, state
            start = seen.get(state)
            if start is not None:
                period = i-start
                blocks, tail = divmod(left, period)
                if blocks:
                    work.skip(period, blocks)
                # The tail has already been observed in this exact cycle.
                if tail:
                    work.skip(tail, 1)
                return True, history[start+tail]
            seen[state] = i
            history.append(state)
        for period in range(previous+1, end//5+1):
            if left < 2*period or work.probes + period > probe_budget:
                break
            curves = _fit(history, period)
            if curves is None:
                continue
            result = _prove(step, curves, period, left//period, work)
            if result is None:
                continue
            blocks, target = result
            take = period*blocks
            if take >= max(128, 12*period) or left-take < period:
                work.skip(period, blocks)
                return True, target
        previous = end//5
        if end < horizon*5 or left < _START or work.probes >= probe_budget:
            break
    return False, state


def _run(step, state, ticks, limit, record):
    if type(ticks) is not int or ticks < 0 or ticks > 10**15:
        raise ValueError("ticks must be a plain integer from 0 through 10**15")
    if limit is not None and (type(limit) is not int or limit < 0):
        raise ValueError("limit must be a nonnegative integer or None")
    if not callable(step) or type(state) is not tuple:
        raise TypeError("expected a step and a state tuple")
    cap = ticks if limit is None else min(ticks, limit)
    work = _Work(record)
    if (ticks >= _START and cap and 1 <= len(state) <= 16
            and _ordinary(state, len(state)) and _eligible(step, len(state))):
        probe_budget = min(32768, max(48, ticks//64))
        # Empty or short phases should not keep an irregular job in the planner.
        rounds = 0
        while ticks-work.ordinary-work.skipped >= _START and rounds < 128:
            hit, state = _search(step, state, ticks-work.ordinary-work.skipped,
                                 cap, work, probe_budget)
            rounds += 1
            if not hit or work.probes >= probe_budget:
                break
            if rounds >= 4 and work.skipped < 8*work.ordinary + 48*work.probes:
                break
    left = ticks-work.ordinary-work.skipped
    if left > cap-work.ordinary:
        raise StepLimit("ordinary step budget is insufficient for the remaining ticks")
    for _ in range(left):
        state = step(*state)
    if not record:
        return state
    return dict(state=state, ordinary=work.ordinary+left, skipped=work.skipped,
                probes=work.probes, jumps=tuple(work.jumps))


def run_steps(step, state, ticks, /, *, limit=None):
    """Return the final state after ticks applications of a trusted integer step.

    Each application is state = step(*state). Pass limit to bound ordinary steps
    on declined or partial matches. A short budget may raise StepLimit. Symbolic
    checks are separate and bounded internally. No results persist between calls.
    """
    return _run(step, state, ticks, limit, False)


def step_report(step, state, ticks, /, *, limit=None):
    """As run_steps, with ordinary and skipped counts and proof work.

    Each jump is (start tick, block size, block count). For exact cycles, the
    last jump may be a previously observed partial block. Symbolic steps are
    counted in probes, separately from real elapsed ticks.
    """
    return _run(step, state, ticks, limit, True)
