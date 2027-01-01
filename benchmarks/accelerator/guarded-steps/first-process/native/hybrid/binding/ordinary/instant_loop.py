"""First answer from a trusted, isolated integer function containing one range loop.

The public interface consumes source, not arbitrary live callables. No function is
executed, no global lookup is inferred and no compiled rule survives the call.
"""
from _ast import (PyCF_ONLY_AST, FunctionDef, Return, Expr, Constant,
                  Assign, AugAssign, For, If, Name, Tuple, UnaryOp, USub, UAdd,
                  Not, BinOp, BoolOp, And, Or, IfExp, Call, Add, Sub, Mult,
                  FloorDiv, Mod, Compare, Eq, NotEq, Lt, LtE, Gt, GtE)

__all__ = ("run", "report", "Unsupported")

_OP = {Add: "+", Sub: "-", Mult: "*", FloorDiv: "//", Mod: "%"}
_CMP = {Eq: "==", NotEq: "!=", Lt: "<", LtE: "<=", Gt: ">", GtE: ">="}
_LO = -(1 << 63)
_HI = (1 << 63) - 1


class Unsupported(ValueError):
    """The isolated function is outside the checked integer subset."""


def _integer(number):
    if type(number) is not int or not _LO <= number <= _HI:
        raise Unsupported("a plain signed 64-bit integer is required")
    return number


def _calculate(op, x, y):
    if op is Add:
        return _integer(x + y)
    if op is Sub:
        return _integer(x - y)
    if op is Mult:
        return _integer(x * y)
    if op is FloorDiv:
        return _integer(x // y)
    if op is Mod:
        return _integer(x % y)
    raise Unsupported("unsupported arithmetic")


def _value(e, env):
    kind = type(e)
    if kind is Constant:
        return _integer(e.value)
    if kind is Name:
        if e.id not in env:
            raise Unsupported("unknown or conditionally defined local")
        return env[e.id]
    if kind is UnaryOp:
        if type(e.op) is USub:
            if type(e.operand) is Constant and type(e.operand.value) is int:
                return _integer(-e.operand.value)
            return _integer(-_value(e.operand, env))
        if type(e.op) is UAdd:
            return _value(e.operand, env)
    if kind is BinOp:
        return _calculate(type(e.op), _value(e.left, env), _value(e.right, env))
    if kind is IfExp:
        return _value(e.body if _test(e.test, env) else e.orelse, env)
    raise Unsupported("expected an integer expression")


def _test(e, env):
    kind = type(e)
    if kind is BoolOp:
        if type(e.op) is And:
            return all(_test(item, env) for item in e.values)
        if type(e.op) is Or:
            return any(_test(item, env) for item in e.values)
    if kind is UnaryOp and type(e.op) is Not:
        return not _test(e.operand, env)
    if kind is Compare:
        x = _value(e.left, env)
        for op, other in zip(e.ops, e.comparators):
            y = _value(other, env)
            t = type(op)
            if t not in _CMP:
                raise Unsupported("unsupported comparison")
            if not ((t is Eq and x == y) or (t is NotEq and x != y)
                    or (t is Lt and x < y) or (t is LtE and x <= y)
                    or (t is Gt and x > y) or (t is GtE and x >= y)):
                return False
            x = y
        return True
    return bool(_value(e, env))


def _assignments(s):
    if type(s) is Assign and len(s.targets) == 1:
        target = s.targets[0]
        if type(target) is Name:
            return [(target.id, None, s.value)]
        if (type(target) is Tuple and type(s.value) is Tuple
                and 1 <= len(target.elts) == len(s.value.elts) <= 16
                and all(type(x) is Name for x in target.elts)):
            return [(x.id, None, y) for x, y in zip(target.elts, s.value.elts)]
    if type(s) is AugAssign and type(s.target) is Name and type(s.op) in _OP:
        return [(s.target.id, type(s.op), s.value)]
    raise Unsupported("expected an integer assignment")


def _outside(statements, env):
    for s in statements:
        if type(s) is If:
            _outside(s.body if _test(s.test, env) else s.orelse, env)
            continue
        values = []
        for name, op, e in _assignments(s):
            if name == "range":
                raise Unsupported("range must be the builtin")
            value = _value(e, env)
            if op is not None:
                if name not in env:
                    raise Unsupported("uninitialized local")
                value = _calculate(op, env[name], value)
            values.append((name, value))
        env.update(values)


def _is_doc(s):
    return type(s) is Expr and type(s.value) is Constant and type(s.value.value) is str


def _check_locals(body, selected):
    # A syntactically dead binding would still change the meaning of range.
    # Reject all unsupported statement forms and binding expressions even
    # in branches that these particular arguments do not take.
    pending = list(body)
    while pending:
        node = pending.pop()
        kind = type(node)
        if kind is If:
            pending.extend(node.body)
            pending.extend(node.orelse)
            pending.append(node.test)
        elif kind is For:
            if node is not selected:
                raise Unsupported("nested loops are outside this subset")
            pending.extend(node.body)
            pending.extend(node.orelse)
            pending.append(node.target)
            if type(node.iter) is not Call:
                raise Unsupported("expected range")
            pending.extend(node.iter.args)
        elif kind is Return:
            pending.append(node.value)
        elif kind in (Assign, AugAssign):
            for key, op, expr in _assignments(node):
                if key == "range":
                    raise Unsupported("range must be the builtin")
                pending.append(expr)
        elif kind is Name:
            if node.id == "range":
                raise Unsupported("range must be the builtin")
        elif kind is Constant:
            if type(node.value) is not int:
                raise Unsupported("expected an integer literal")
        elif kind is Tuple:
            pending.extend(node.elts)
        elif kind is IfExp:
            pending.extend((node.test, node.body, node.orelse))
        elif kind is BinOp:
            pending.extend((node.left, node.right))
        elif kind is UnaryOp:
            pending.append(node.operand)
        elif kind is BoolOp:
            pending.extend(node.values)
        elif kind is Compare:
            pending.append(node.left)
            pending.extend(node.comparators)
        else:
            raise Unsupported("unsupported statement or expression")


def _read(source, name, args):
    if type(source) not in (bytes, str) or type(name) is not str:
        raise TypeError("supply source text or bytes and a function name")
    if not 0 < len(source) <= 131072 or not source.isascii():
        raise Unsupported("use 1 to 131072 ASCII characters")
    if type(source) is bytes:
        # Decode bytes literally only when no source encoding is declared.
        # A codec can otherwise reinterpret even an all-ASCII source file.
        for line in source.replace(b"\r\n", b"\n").replace(b"\r", b"\n").split(b"\n", 2)[:2]:
            if b"coding" in line and line.lstrip().startswith(b"#"):
                raise Unsupported("use plain ASCII bytes without a coding cookie")
        source = source.decode("ascii")
    try:
        tree = compile(source, "<loop>", "exec", PyCF_ONLY_AST, dont_inherit=True)
    except (SyntaxError, RecursionError, ValueError) as err:
        raise Unsupported("cannot parse this function") from err
    body = tree.body
    if body and _is_doc(body[0]):
        body = body[1:]
    if not body or any(type(f) is not FunctionDef or f.name == "range" for f in body):
        raise Unsupported("use isolated functions without module statements")
    for f in body:
        a = f.args
        arguments = a.posonlyargs + a.args + a.kwonlyargs + [a.vararg, a.kwarg]
        if (f.decorator_list or getattr(f, "type_params", ()) or f.returns
                or any(p is not None and p.annotation for p in arguments)
                or any(x is not None and type(x) is not Constant
                       for x in a.defaults + a.kw_defaults)):
            raise Unsupported("use only plain function definitions")
    chosen = [f for f in body if f.name == name]
    if len(chosen) != 1:
        raise Unsupported("choose exactly one function")
    fn = chosen[0]
    spec = fn.args
    params = spec.posonlyargs + spec.args
    if (spec.vararg or spec.kwarg or spec.kwonlyargs or spec.defaults or fn.decorator_list
            or getattr(fn, "type_params", ()) or fn.returns or any(p.annotation for p in params)):
        raise Unsupported("use plain positional arguments")
    if len(args) != len(params):
        raise TypeError("wrong argument count")
    env = {p.arg: _integer(v) for p, v in zip(params, args)}
    if len(env) != len(params) or "range" in env:
        raise Unsupported("invalid argument names")
    body = fn.body
    if body and _is_doc(body[0]):
        body = body[1:]
    positions = [i for i, s in enumerate(body) if type(s) is For]
    if len(positions) != 1 or type(body[-1]) is not Return:
        raise Unsupported("expected one outer for-loop and a final return")
    i = positions[0]
    loop = body[i]
    it = loop.iter
    if (type(loop.target) is not Name or loop.target.id == "range" or loop.orelse
            or type(it) is not Call or type(it.func) is not Name or it.func.id != "range"
            or it.keywords or not 1 <= len(it.args) <= 3):
        raise Unsupported("expected one builtin range and a scalar index")
    _check_locals(body, loop)
    _outside(body[:i], env)
    limits = [_value(a, env) for a in it.args]
    span = range(*limits)
    try:
        count = len(span)
    except OverflowError as err:
        raise Unsupported("too many iterations") from err
    if count > 100_000_000:
        raise Unsupported("too many iterations")
    return env, loop, span, body[i+1:-1], body[-1].value


class _Emitter:
    """Rename each local, take simultaneous RHS snapshots and preserve branches."""

    def __init__(self, target):
        self.index = target
        self.names = {}
        self.used_index = False
        self.lines = []
        self.temp = 0

    def name(self, key):
        if key == self.index:
            self.used_index = True
            return "idx"
        if key == "range":
            raise Unsupported("range must be the builtin")
        unique = self.names.get(key)
        if unique is None:
            unique = "v" + str(len(self.names))
            self.names[key] = unique
        return unique

    def expression(self, e, test=False):
        show = self.expression
        kind = type(e)
        if kind is Constant:
            return str(_integer(e.value))
        if kind is Name:
            return self.name(e.id)
        if kind is BinOp and type(e.op) in _OP:
            return f"({show(e.left)} {_OP[type(e.op)]} {show(e.right)})"
        if kind is UnaryOp:
            if type(e.op) is UAdd:
                return show(e.operand)
            if type(e.op) is USub:
                if type(e.operand) is Constant and type(e.operand.value) is int:
                    return str(_integer(-e.operand.value))
                return f"(-{show(e.operand)})"
            if test and type(e.op) is Not:
                return f"(not {show(e.operand, True)})"
        if kind is IfExp:
            return f"({show(e.body, test)} if {show(e.test, True)} else {show(e.orelse, test)})"
        if test and kind is BoolOp:
            op = " and " if type(e.op) is And else " or "
            return "(" + op.join(show(x, True) for x in e.values) + ")"
        if test and kind is Compare:
            parts = []
            x = show(e.left)
            for op, y in zip(e.ops, e.comparators):
                if type(op) not in _CMP:
                    raise Unsupported("unsupported comparison")
                rhs = show(y)
                parts.append(f"({x} {_CMP[type(op)]} {rhs})")
                x = rhs
            # Pure arithmetic allows a second evaluation of a middle operand.
            return "(" + " and ".join(parts) + ")"
        raise Unsupported("unsupported loop expression")

    def block(self, statements, level=1):
        indent = "    " * level
        for s in statements:
            if type(s) is If:
                self.lines.append(f"{indent}if {self.expression(s.test, True)}:")
                self.block(s.body, level + 1)
                if s.orelse:
                    self.lines.append(indent + "else:")
                    self.block(s.orelse, level + 1)
                continue
            pending = []
            assignments = _assignments(s)
            for key, op, e in assignments:
                if key == self.index:
                    raise Unsupported("do not reassign the loop index")
                name = self.name(key)
                rhs = self.expression(e)
                if op is not None:
                    rhs = f"({name} {_OP[op]} {rhs})"
                if len(assignments) > 1:
                    scratch = "tmp" + str(self.temp)
                    self.temp += 1
                    self.lines.append(f"{indent}{scratch} = {rhs}")
                    rhs = scratch
                pending.append(f"{indent}{name} = {rhs}")
            self.lines.extend(pending)

    def lower(self, loop, span, env):
        self.block(loop.body)
        keys = [k for k in self.names if k in env]
        fields = [self.names[k] for k in keys]
        init = [str(env[k]) for k in keys]
        prelude = []
        if self.used_index:
            if span and not _LO <= (len(span) - 1) * span.step <= _HI:
                # A valid index can be the sum of two opposing large values.
                # In this case an ordinal times the stride may not fit.
                fields.append("idx")
                init.append(str(span.start))
                self.lines.append(f"    idx += {span.step} if idx != {span[-1]} else 0")
            else:
                fields.append("pos")
                init.append("0")
                prelude.append(f"    idx = {span.start} + pos * {span.step}")
                self.lines.append("    pos += 1")
        if not fields:
            fields.append("unused")
            init.append("0")
        if len(fields) > 16:
            raise Unsupported("too many live fields")
        # Locals without initial values must be defined on every path to
        # each read in a single iteration. The engine checks this condition.
        rows = ["def initial(seed):", "    return " + ", ".join(init) + ",",
                "def step(" + ", ".join(fields) + "):", *prelude, *self.lines,
                "    return " + ", ".join(fields) + ","]
        return keys, ("\n".join(rows) + "\n").encode("ascii")


def _evaluate(source, name, args, detailed):
    env, loop, span, tail, result = _read(source, name, args)
    key = loop.target.id
    keys, rule = _Emitter(key).lower(loop, span, env)
    import stepfast_native as engine
    if detailed:
        info = engine.report(rule, 0, len(span))
        state = info.pop("state")
    else:
        state = engine.run(rule, 0, len(span))
    env.update(zip(keys, state))
    if span:
        env[key] = span[-1]
    _outside(tail, env)
    if type(result) is Tuple and 1 <= len(result.elts) <= 16:
        value = tuple(_value(item, env) for item in result.elts)
    else:
        value = _value(result, env)
    if detailed:
        return dict(value=value, **info)
    return value


def run(source, name, *args):
    """Compute the integer or tuple returned by one local integer range loop."""
    return _evaluate(source, name, args, False)


def report(source, name, *args):
    """As run(), with the value and a separate accounting of the iterations."""
    return _evaluate(source, name, args, True)
