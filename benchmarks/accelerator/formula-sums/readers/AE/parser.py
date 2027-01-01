"""Read one sum using Python's syntax tree, without executing the input.

Polynomials use the required output order throughout. A tuple ends after
the linear, quadratic or cubic terms. Addition trims cancelled terms.
Degrees of nonzero factors add, so multiplication can use the lengths
to pick a short fixed formula without tracking exponent pairs.
"""
from ast import (parse, Call, GeneratorExp, Name, Constant, IfExp, BinOp, Tuple,
                 UnaryOp, UAdd, USub, Pow, Mult, Add, Sub, FloorDiv, BoolOp,
                 And, Compare, Lt, LtE, Gt, GtE, Eq, NotEq)


_ZERO = (0,) * 10
_SMALL = 10**15
_LIMIT = 10**60
_NEG_LIMIT = -_LIMIT
_OPS = (Lt, LtE, Gt, GtE, Eq, NotEq)
_SIGNS = ("<", "<=", ">", ">=", "==", "!=")
_FIRST = " for x in range(n)"
_SECOND = " for y in range(h)"


def _bounded(p):
    if max(p) > _LIMIT or min(p) < _NEG_LIMIT:
        raise ValueError
    return p


def _add(p, q, sign):
    m, n = len(p), len(q)
    if m == n == 3:
        return _bounded((p[0]+sign*q[0], p[1]+sign*q[1], p[2]+sign*q[2]))
    if n < m:
        q += _ZERO[:m-n]
    elif m < n:
        p += _ZERO[:n-m]
    r = (p[0]+sign*q[0], p[1]+sign*q[1], p[2]+sign*q[2],
         p[3]+sign*q[3], p[4]+sign*q[4], p[5]+sign*q[5])
    if len(p) == 10:
        r += (p[6]+sign*q[6], p[7]+sign*q[7], p[8]+sign*q[8], p[9]+sign*q[9])
        if m == n and not (r[6] or r[7] or r[8] or r[9]):
            r = r[:6]
    if m == n and len(r) == 6 and not (r[3] or r[4] or r[5]):
        r = r[:3]
    return _bounded(r)


def _mul(p, q):
    # Put the lower degree on the right. For a nonzero product of
    # degree at most three at least one factor has to be affine.
    if len(p) < len(q):
        p, q = q, p
    if len(q) != 3:
        raise ValueError
    a, b, c = q
    if not (b or c):
        if not a:
            return (0, 0, 0)
        if len(p) == 3:
            return _bounded((a*p[0], a*p[1], a*p[2]))
        return _bounded(tuple(a*v for v in p))
    if len(p) == 3:
        u, v, w = p
        if not (v or w):
            return _bounded((u*a, u*b, u*c))
        return _bounded((u*a, v*a+u*b, w*a+u*c, v*b, w*b+v*c, w*c))
    if len(p) != 6:
        raise ValueError
    u, v, w, r, s, t = p
    return _bounded((u*a, v*a+u*b, w*a+u*c,
                     r*a+v*b, s*a+v*c+w*b, t*a+w*c,
                     r*b, s*b+r*c, t*b+s*c, t*c))


def _argument(node, function):
    if (type(node) is Call and type(node.func) is Name
            and node.func.id == function and len(node.args) == 1 and not node.keywords):
        return node.args[0]
    raise ValueError


def _range(loop, variable, size):
    bound = _argument(loop.iter, "range")
    if (loop.is_async or type(loop.target) is not Name or loop.target.id != variable
            or type(bound) is not Name or bound.id != size):
        raise ValueError


def _parts(source):
    # When the loops are literal grammar tokens, parse only the expressions.
    # The input cannot contain a comma, so a pair lets us parse the charge
    # and filter together. Keep the charge balanced across that delimiter.
    # Below 400 characters the full form cannot exceed 200 nested brackets.
    if len(source) < 400 and source.startswith("sum(") and source[-1] == ")":
        body, found, tail = source[4:-1].partition(_FIRST)
        if found:
            grid = tail.startswith(_SECOND)
            if grid:
                tail = tail[len(_SECOND):]
            if not tail:
                text = body.lstrip(" ")
                return text, parse(text, mode="eval").body, None, grid
            if tail.startswith(" if ") and body.count("(") == body.count(")"):
                text = body.lstrip(" ") + "," + tail[4:]
                pair = parse(text, mode="eval").body
                if type(pair) is not Tuple or len(pair.elts) != 2:
                    raise ValueError
                return text, pair.elts[0], pair.elts[1], grid

    gen = _argument(parse(source, mode="eval").body, "sum")
    if type(gen) is not GeneratorExp:
        raise ValueError
    loops = gen.generators
    if len(loops) not in (1, 2) or len(loops[-1].ifs) > 1:
        raise ValueError
    _range(loops[0], "x", "n")
    if len(loops) == 2:
        if loops[0].ifs:
            raise ValueError
        _range(loops[1], "y", "h")
    test = loops[-1].ifs[0] if loops[-1].ifs else None
    return source, gen.elt, test, len(loops) == 2


def _comparison(node):
    if type(node) is not Compare or len(node.ops) != 1:
        raise ValueError
    return _SIGNS[_OPS.index(type(node.ops[0]))], node.left, node.comparators[0]


def _horner(p):
    tree = 0
    for term in (p[6], p[3], p[1], p[0]):
        if tree:
            tree = ("*", tree, "x")
            if term:
                tree = ("+", tree, term)
        else:
            tree = term
    return tree


class _Reader:
    __slots__ = ("source", "params", "unused", "remaining", "grid", "line")

    def __init__(self, source, params, grid):
        self.source = source
        self.params = params
        self.unused = set(params)
        self.remaining = 320
        self.grid = grid
        # False forbids floors. None permits the first floor to set the
        # line. A tuple means all further floors must match that line.
        self.line = False

    def literal(self, node):
        if type(node) is Constant:
            v = node.value
            if (type(v) is int and 0 <= v <= _SMALL
                    and self.source[node.col_offset:node.end_col_offset] == str(v)):
                return v
        raise ValueError

    def floor(self, node, depth=1):
        # This method is always entered with nested floors disabled.
        if type(node) is not BinOp or type(node.op) is not FloorDiv:
            raise ValueError
        p = self.poly(node.left, depth+1)
        if type(node.right) is Name:
            key = node.right.id
            self.unused.discard(key)
            d = self.params[key]
        else:
            d = self.literal(node.right)
        if len(p) != 3 or p[2] or abs(p[1]) > _SMALL or abs(p[0]) > _SMALL or d < 1:
            raise ValueError
        return p[1], p[0], d

    def poly(self, node, depth=1):
        self.remaining -= 1
        if self.remaining < 0 or depth > 32:
            raise ValueError
        kind = type(node)
        if kind is Name:
            key = node.id
            if key == "x":
                return (0, 1, 0)
            if key == "y" and self.grid:
                return (0, 0, 1)
            self.unused.discard(key)
            return (self.params[key], 0, 0)
        if kind is Constant:
            return (self.literal(node), 0, 0)
        if kind is UnaryOp:
            p = self.poly(node.operand, depth+1)
            if type(node.op) is USub:
                if len(p) == 3:
                    return -p[0], -p[1], -p[2]
                return tuple(-a for a in p)
            if type(node.op) is UAdd:
                return p
            raise ValueError
        if kind is not BinOp:
            raise ValueError
        op = type(node.op)
        if op is FloorDiv:
            allowed = self.line
            if allowed is False:
                raise ValueError
            self.line = False
            line = self.floor(node, depth)
            if allowed is not None and line != allowed:
                raise ValueError
            self.line = line
            return (0, 0, 1)
        p = self.poly(node.left, depth+1)
        if op is Pow:
            exponent = self.literal(node.right)
            if exponent == 2:
                return _mul(p, p)
            if exponent == 3:
                return _mul(_mul(p, p), p)
            raise ValueError
        q = self.poly(node.right, depth+1)
        if op is Mult:
            return _mul(p, q)
        if op is Add:
            return _add(p, q, 1)
        if op is Sub:
            return _add(p, q, -1)
        raise ValueError

    def weights(self, node):
        if node is None:
            return _ZERO
        p = self.poly(node)
        if max(p) > 10**6 or min(p) < -10**6:
            raise ValueError
        return p + _ZERO[len(p):]

    def constraints(self, node, out, depth=0):
        if depth > 24:
            raise ValueError
        if type(node) is BoolOp and type(node.op) is And:
            for part in node.values:
                self.constraints(part, out, depth+1)
            return
        op, lhs, rhs = _comparison(node)
        delta = _add(self.poly(lhs), self.poly(rhs), -1)
        if len(delta) != 3 or op == "!=":
            raise ValueError
        k, a, b = delta
        if abs(a) > _SMALL or abs(b) > _SMALL:
            raise ValueError
        if op == "==":
            out.extend(((a, b, -k), (-a, -b, k)))
        elif op[0] == "<":
            out.append((a, b, -k - (op == "<")))
        else:
            out.append((-a, -b, k - (op == ">")))
        if len(out) > 48 or abs(out[-1][2]) > 10**30:
            raise ValueError

    def single(self, n, charge, test):
        other = None
        if type(charge) is IfExp:
            if test is not None:
                raise ValueError
            charge, test, other = charge.body, charge.test, charge.orelse
        if test is None:
            self.line = None
            weights = self.weights(charge)
            return "rounded", (n, *(self.line or (0, 0, 1)), weights)
        op, lhs, rhs = _comparison(test)
        if type(lhs) is BinOp and type(lhs.op) is FloorDiv:
            left = self.floor(lhs)
            right = self.floor(rhs)
            self.line = left
            return "paired", (n, left, op, right, self.weights(charge), self.weights(other))
        p = _add(self.poly(lhs), self.poly(rhs), -1)
        if len(p) > 6 or max(p) > 10**30 or min(p) < -10**30:
            raise ValueError
        # In this mode neither y nor a floor can occur.
        a = p[3] if len(p) == 6 else 0
        yes = _horner(self.weights(charge))
        no = _horner(self.weights(other))
        return "rate", (n, ("if", op, a, p[1], p[0], yes, no))


def read(source, params):
    """Read a pre-screened ASCII string and parameter dictionary or decline."""
    try:
        text, charge, test, grid = _parts(source)
        n = params["n"]
        if n < 0:
            return None
        reader = _Reader(text, params, grid)
        reader.unused.discard("n")
        if grid:
            h = params["h"]
            if h < 0:
                return None
            reader.unused.discard("h")
            rules = []
            if test is not None:
                reader.constraints(test, rules)
            result = "grid", (n, h, tuple(rules), reader.weights(charge))
        else:
            result = reader.single(n, charge, test)
        return None if reader.unused else result
    except Exception:
        # A parser error, invalid shape, missing name or bound failure
        # delegates the original request to the caller's full reader.
        return None
