"""Parse four additional shapes after the original sum reader declines.

Match complete statements. Bind only plain inputs, check every loaded
builtin on each call and leave the original function in charge of errors.
"""
from builtins import divmod as _divmod, len as _len

from . import _loop_plan as plan
from ._loop_plan import ast, _LIMIT, _literal, _range, _require, _sum


_BUILTINS = {"range": _range, "len": _len, "divmod": _divmod, "sum": _sum}


def _name(node):
    _require(isinstance(node, ast.Name))
    return node.id


def _pair(node):
    _require(isinstance(node, (ast.Tuple, ast.List)) and len(node.elts) == 2)
    return node.elts


def _assignment(stmt):
    _require(isinstance(stmt, ast.Assign) and len(stmt.targets) == 1)
    return stmt.targets[0], stmt.value


def _set(stmt):
    target, value = _assignment(stmt)
    return _name(target), value


def _call(node, name, count):
    _require(isinstance(node, ast.Call) and _name(node.func) == name
             and not node.keywords and len(node.args) == count)
    return node.args


def _increment(stmt, accumulator):
    _require(isinstance(stmt, ast.AugAssign) and _name(stmt.target) == accumulator
             and isinstance(stmt.op, (ast.Add, ast.Sub)))
    return (1 if isinstance(stmt.op, ast.Add) else -1), stmt.value


def _returned(stmt):
    _require(isinstance(stmt, ast.Return))
    return stmt.value


def _loop(stmt):
    _require(isinstance(stmt, ast.For) and not stmt.orelse)
    return _name(stmt.target)


def _fetch(key, env):
    return env[key] if type(key) is str else key


def _member(test, item, other):
    _require(isinstance(test, ast.Compare) and len(test.ops) == 1
             and isinstance(test.ops[0], ast.In) and _name(test.left) == item
             and _name(test.comparators[0]) == other)


def _table(node, state, names):
    _require(isinstance(node, ast.Subscript) and _name(node.slice) == state)
    table = _name(node.value)
    _require(table in names)
    return table


class Routes:
    _bind = plan._Loop._bind

    def __init__(self, code, node):
        self.code = code
        self.names = code.co_varnames[:code.co_argcount + code.co_kwonlyargcount]
        self.indices = {key: i for i, key in enumerate(self.names)}
        _require(0 < len(self.names) <= 62 and _BUILTINS.keys().isdisjoint(
            code.co_varnames + code.co_cellvars))
        self.builtins = tuple((key, _BUILTINS[key]) for key in code.co_names)
        body = node.body
        first = body[0]
        if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                and type(first.value.value) is str):
            body = body[1:]
        _require(len(body) >= 3)
        self.initial = 0
        self.tables = ()
        if isinstance(body[0], ast.Assign) and isinstance(body[0].value, ast.Call):
            self._meet(body)
            return
        _require(not code.co_cellvars and len(body) in (3, 4))
        loop = body[-2]
        counter = _loop(loop)
        result = _name(_returned(body[-1]))
        self._fresh(counter, result)
        self.size = self._bound(_call(loop.iter, "range", 1)[0])
        if len(body) == 4:
            self._route(body[:2], loop.body, counter, result)
            return
        target, value = _set(body[0])
        _require(target == result)
        self.initial = _literal(value)
        if isinstance(loop.body[-1], ast.While):
            self._digit(loop.body, counter, result)
        else:
            self._price(loop.body, counter, result)

        from ._loop_charges import translate
        translate(self)

    def _fresh(self, *keys):
        _require(len(set(keys)) == len(keys)
                 and not any(k in self.indices or k in _BUILTINS for k in keys))

    def _bound(self, node):
        if isinstance(node, ast.Name):
            _require(node.id in self.indices)
            return node.id
        return _literal(node)

    def _meet(self, body):
        first, a = _set(body[0])
        second, b = _set(body[1])
        self._fresh(first, second)
        self.ranges = tuple(tuple(self._bound(v) for v in _call(call, "range", 3))
                            for call in (a, b))
        rest = body[2:]
        if isinstance(rest[0], ast.If):
            swap = rest[0]
            test = swap.test
            _require(isinstance(test, ast.Compare) and len(test.ops) == 1
                     and isinstance(test.ops[0], (ast.Gt, ast.Lt))
                     and not swap.orelse and len(swap.body) == 1)
            left, right = (_name(_call(x, "len", 1)[0])
                           for x in (test.left, test.comparators[0]))
            _require({left, right} == {first, second})
            lhs, rhs = _assignment(swap.body[0])
            order = tuple(map(_name, _pair(lhs)))
            _require(set(order) == {first, second}
                     and tuple(map(_name, _pair(rhs))) == order[::-1])
            rest = rest[1:]
        if len(rest) == 1:
            gen = _call(_returned(rest[0]), "sum", 1)[0]
            _require(isinstance(gen, ast.GeneratorExp) and len(gen.generators) == 1)
            clause = gen.generators[0]
            item = _name(clause.target)
            self._fresh(first, second, item)
            _require(not clause.is_async and _name(clause.iter) == first)
            if clause.ifs:
                _require(len(clause.ifs) == 1 and _literal(gen.elt) == 1)
                _member(clause.ifs[0], item, second)
            else:
                _member(gen.elt, item, second)
        else:
            _require(len(rest) == 3)
            count, start = _set(rest[0])
            self.initial = _literal(start)
            loop = rest[1]
            item = _loop(loop)
            self._fresh(first, second, item, count)
            _require(_name(loop.iter) == first and len(loop.body) == 1
                     and _name(_returned(rest[2])) == count)
            branch = loop.body[0]
            if isinstance(branch, ast.If):
                _require(not branch.orelse and len(branch.body) == 1)
                _member(branch.test, item, second)
                sign, one = _increment(branch.body[0], count)
                _require(sign == 1 and _literal(one) == 1)
            else:
                sign, test = _increment(branch, count)
                _require(sign == 1)
                _member(test, item, second)
        self.kind = "meetings"

    def _route(self, setup, statements, counter, result):
        assignments = dict(_set(stmt) for stmt in setup)
        _require(len(assignments) == 2 and result in assignments)
        self.initial = _literal(assignments.pop(result))
        state, source = assignments.popitem()
        self._fresh(counter, result, state)
        self.start = self._bound(source)
        self.after = False
        if len(statements) == 1:
            lhs, rhs = _assignment(statements[0])
            targets = tuple(map(_name, _pair(lhs)))
            _require(set(targets) == {state, result})
            updates = dict(zip(targets, _pair(rhs)))
            move, charge = updates[state], updates[result]
            _require(isinstance(charge, ast.BinOp) and _name(charge.left) == result
                     and isinstance(charge.op, (ast.Add, ast.Sub)))
            self.sign = 1 if isinstance(charge.op, ast.Add) else -1
            charge = charge.right
        else:
            _require(len(statements) == 2)
            self.after = isinstance(statements[0], ast.Assign)
            update, advance = statements[::-1] if self.after else statements
            self.sign, charge = _increment(update, result)
            target, move = _set(advance)
            _require(target == state)
        self.tables = (_table(move, state, self.indices), _table(charge, state, self.indices))
        _require(self.size not in self.tables and self.start not in self.tables)
        self.kind = "walk"

    def _digit(self, body, counter, result):
        _require(len(body) in (1, 2))
        cursor = counter
        if len(body) == 2:
            cursor, initial = _set(body[0])
            self._fresh(counter, result, cursor)
            _require(_name(initial) == counter)
        loop = body[-1]
        _require(not loop.orelse)
        if isinstance(loop.test, ast.Compare):
            test = loop.test
            _require(len(test.ops) == 1 and isinstance(test.ops[0], (ast.Gt, ast.NotEq))
                     and _name(test.left) == cursor and _literal(test.comparators[0]) == 0)
        else:
            _require(_name(loop.test) == cursor)
        if len(loop.body) == 2:
            lhs, rhs = _assignment(loop.body[0])
            quotient, digit = map(_name, _pair(lhs))
            value, divisor = _call(rhs, "divmod", 2)
            _require(quotient == cursor and _name(value) == cursor)
            self.radix = self._bound(divisor)
            charge = loop.body[1]
        else:
            _require(len(loop.body) == 3)
            digit, rem = _set(loop.body[0])
            _require(isinstance(rem, ast.BinOp) and isinstance(rem.op, ast.Mod)
                     and _name(rem.left) == cursor)
            self.radix = self._bound(rem.right)
            update, charge = loop.body[1:]
            if isinstance(update, ast.AugAssign) and _name(update.target) == result:
                update, charge = charge, update
            if isinstance(update, ast.AugAssign):
                _require(_name(update.target) == cursor and isinstance(update.op, ast.FloorDiv))
                divisor = update.value
            else:
                target, division = _set(update)
                _require(target == cursor and isinstance(division, ast.BinOp)
                         and isinstance(division.op, ast.FloorDiv) and _name(division.left) == cursor)
                divisor = division.right
            _require(self._bound(divisor) == self.radix)
        self._fresh(digit, counter, result)
        _require(digit != cursor)
        self.sign, self.term = _increment(charge, result)
        self.variable = digit
        self.kind = "digits"

    def _price(self, body, counter, result):
        _require(len(body) <= 12)
        self.variable = counter
        self.lines = []
        targets = {counter, result}
        for statement in body[:-1]:
            if isinstance(statement, ast.If):
                _require(len(statement.body) == len(statement.orelse) == 1)
                key, yes = _set(statement.body[0])
                other, no = _set(statement.orelse[0])
                _require(key == other)
                expr = ast.IfExp(test=statement.test, body=yes, orelse=no)
            else:
                key, expr = _set(statement)
            self._fresh(key)
            _require(key not in targets)
            targets.add(key)
            self.lines.append((key, expr))
        self.sign, self.term = _increment(body[-1], result)
        self.kind = "price"

    def prepare(self, fn, args, kwargs):
        if (fn.__code__ is not self.code or type(fn.__globals__) is not dict
                or type(fn.__builtins__) is not dict):
            return None
        for name, value in self.builtins:
            if fn.__globals__.get(name, fn.__builtins__.get(name)) is not value:
                return None
        values = self._bind(fn, args, kwargs)
        if values is None:
            return None
        env = dict(zip(self.names, values))
        limit = 2**63 - 1 if self.kind == "meetings" else _LIMIT
        for name, value in env.items():
            if name in self.tables:
                if (type(value) is not tuple and type(value) is not list) or len(value) > 200000:
                    return None
            elif type(value) is not int or abs(value) > limit:
                return None
        try:
            return self._prepare(env)
        except (ValueError, TypeError, OverflowError, RecursionError):
            return None

    def _prepare(self, env):
        if self.kind == "meetings":
            left, right = (_range(*(_fetch(v, env) for v in axis)) for axis in self.ranges)
            if len(left) <= plan._SMALL:
                return None
            len(right)  # Check for length overflow even in the optional swap.
            return self.kind, (left, right)
        n = _fetch(self.size, env)
        if n <= plan._SMALL:
            return None
        if self.kind == "walk":
            from .walk import _validate
            links, costs = (tuple(env[t]) for t in self.tables)
            start = _fetch(self.start, env)
            _validate(links, costs, ((start, n),))
            if self.after:
                start = links[start]
            return self.kind, (links, costs, ((start, n),), self.sign)
        from ._loop_charges import price, weights
        if self.kind == "digits":
            base = _fetch(self.radix, env)
            _require(2 <= base <= 36)
            return self.kind, (n, weights(self, env, base))
        return self.kind, (n, price(self, env))
