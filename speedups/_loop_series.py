"""Read combinations of counters, rounding, repeated schedules and routes.

Accept entire statement sequences only. All variable names refer to a bound
argument or a checked local. No suggested expression is executed.
"""
from builtins import min as _min, int as _int, str as _str
from . import _loop_plan as plan
from ._loop_plan import _literal, _require, _range, _sum, ast
from ._loop_routes import (
    Routes, _call, _fetch, _increment, _loop, _name, _returned, _set, _table,
)


_RESERVED = {"range", "sum", "int", "str", "min", "len", "divmod"}


def _scalar(name, env):
    value = _fetch(name, env)
    _require(type(value) is int)
    return value


def _binary(expr, operator):
    _require(isinstance(expr, ast.BinOp) and isinstance(expr.op, operator))
    return expr.left, expr.right


def _comparison(test):
    _require(isinstance(test, ast.Compare) and len(test.ops) == 1
             and isinstance(test.ops[0], (ast.Eq, ast.NotEq)))
    return test.left, test.comparators[0], isinstance(test.ops[0], ast.Eq)


class Series(Routes):
    def __init__(self, code, node):
        self.code = code
        self.names = code.co_varnames[:code.co_argcount + code.co_kwonlyargcount]
        self.indices = {v:i for i,v in enumerate(self.names)}
        _require(0 < len(self.names) <= 62 and _RESERVED.isdisjoint(
            code.co_varnames + code.co_cellvars))
        self.initial = 0
        self.tables = ()
        self.builtins = (("range", _range),)
        body = node.body
        first = body[0]
        if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                and type(first.value.value) is str):
            body = body[1:]
        _require(body)
        result = _returned(body[-1])
        if len(body) == 1:
            self._sum(result)
            return
        _require(not code.co_cellvars and 3 <= len(body) <= 8)
        loop = body[-2]
        counter = _loop(loop)
        self._fresh(counter)
        self.size = self._bound(_call(loop.iter, "range", 1)[0])
        if "min" in code.co_names:
            self._cap(body[:-2], loop.body, counter, _name(result))
        elif len(loop.body) == 3 and isinstance(loop.body[1], ast.If):
            self._change(body[:-2], loop.body, counter, _name(result))
        else:
            self._running(body[:-2], loop.body, counter, result)

    def _fresh(self, *keys):
        super()._fresh(*keys)
        _require(_RESERVED.isdisjoint(keys))

    def _sum(self, expr):
        gen = _call(expr, "sum", 1)[0]
        _require(isinstance(gen, ast.GeneratorExp) and len(gen.generators) in (1,2))
        _require(all(not g.ifs and not g.is_async for g in gen.generators))
        self.builtins += (("sum", _sum),)
        outer = gen.generators[0]
        item = _name(outer.target)
        self._fresh(item)
        if len(gen.generators) == 2:
            inner = gen.generators[1]
            digit = _name(inner.target)
            self._fresh(item, digit)
            _require(_name(_call(inner.iter, "str", 1)[0]) == item)
            _require(isinstance(gen.elt, ast.Subscript)
                     and _name(_call(gen.elt.slice, "int", 1)[0]) == digit)
            prices = _name(gen.elt.value)
            _require(prices in self.indices)
            self.tables = (prices,)
            first, stop = _call(outer.iter, "range", 2)
            self.first = self._bound(first)
            bounds = _binary(stop, ast.Add) if isinstance(stop, ast.BinOp) else (stop,)
            self.ends = tuple(self._bound(t) for t in bounds)
            # int and str are looked up in the generator's nested code.
            self.builtins += (("int", _int), ("str", _str))
            self.kind = "serials"
            return

        self.size = self._bound(_call(outer.iter, "range", 1)[0])
        left, right, self.equal = _comparison(gen.elt)
        self.parts = []
        for term in (left, right):
            ratio, modulus = _binary(term, ast.Mod)
            index, divisor = _binary(ratio, ast.FloorDiv)
            sign, offset = 1, 0
            if isinstance(index, ast.BinOp):
                _require(isinstance(index.op, (ast.Add, ast.Sub)))
                x, y = index.left, index.right
                if isinstance(index.op, ast.Sub):
                    sign = -1
                elif isinstance(y, ast.Name) and y.id == item:
                    x, y = y, x
                index, offset = x, self._bound(y)
            _require(_name(index) == item)
            self.parts.append((self._bound(divisor), self._bound(modulus), sign, offset))
        self.kind = "clocks"

    def _change(self, setup, body, counter, result):
        _require(len(setup) == 2)
        values = dict(_set(s) for s in setup)
        _require(len(values) == 2 and result in values)
        self.initial = _literal(values.pop(result))
        state, start = values.popitem()
        self.start = self._bound(start)
        dest, transition = _set(body[0])
        self._fresh(state, result, counter, dest)
        links = _table(transition, state, self.indices)
        branch = body[1]
        _require(len(branch.body) == 1 and not branch.orelse)
        left, right, self.equal = _comparison(branch.test)
        _require(isinstance(left, ast.Subscript) and isinstance(right, ast.Subscript))
        a, b = _name(left.slice), _name(right.slice)
        _require({a,b} == {state, dest})
        labels = _table(left, a, self.indices)
        _require(_table(right, b, self.indices) == labels)
        self.sign, fee = _increment(branch.body[0], result)
        self.fee = self._bound(fee)
        target, new = _set(body[2])
        _require(target == state and _name(new) == dest)
        self.tables = (links, labels)
        self.kind = "changes"

    def _cap(self, setup, body, counter, result):
        _require(len(setup) == 2 and len(body) == 3)
        values = dict(_set(s) for s in setup)
        _require(len(values) == 2 and result in values)
        self.initial = _literal(values.pop(result))
        pivot, expr = values.popitem()
        top, bottom = _binary(expr, ast.FloorDiv)
        self.top, self.bottom = self._bound(top), self._bound(bottom)
        limit, choice = _set(body[0])
        index, tick = _set(body[1])
        self._fresh(result, pivot, counter, limit, index)
        _require(isinstance(choice, ast.IfExp))
        test = choice.test
        _require(isinstance(test, ast.Compare) and len(test.ops) == 1
                 and _name(test.left) == counter and _name(test.comparators[0]) == pivot
                 and isinstance(test.ops[0], (ast.Lt, ast.GtE)))
        self.old, self.new = self._bound(choice.body), self._bound(choice.orelse)
        if isinstance(test.ops[0], ast.GtE):
            self.old, self.new = self.new, self.old
        phase, period = _binary(tick, ast.Mod)
        self.period = self._bound(period)
        if isinstance(phase, ast.Name):
            _require(phase.id == counter)
            self.offset = 0
        else:
            a, b = _binary(phase, ast.Add)
            if isinstance(a, ast.Name) and a.id == counter:
                a, b = b, a
            _require(_name(b) == counter)
            self.offset = self._bound(a)
        self.sign, charge = _increment(body[2], result)
        table, cap = _call(charge, "min", 2)
        if isinstance(table, ast.Name):
            table, cap = cap, table
        _require(_name(cap) == limit)
        self.tables = (_table(table, index, self.indices),)
        self.builtins += (("min", _min),)
        self.kind = "capacity"

    def _running(self, setup, body, counter, result):
        from ._loop_charges import _expression
        available = set(self.names)
        self.setup = []
        for stmt in setup:
            key, value = _set(stmt)
            self._fresh(counter, key)
            _require(key not in available)
            self.setup.append((key, _expression(value, available, None)))
            available.add(key)
        split = next((i for i, s in enumerate(body) if isinstance(s, ast.AugAssign)), len(body))
        _require(2 <= len(body)-split <= 5 and split <= 8)
        update = body[split]
        self.total = _name(update.target)
        _require(self.total in available and self.total not in self.indices)
        self.sign, term = _increment(update, self.total)
        moving = {self.total}
        self.steps = []
        for stmt in body[split+1:]:
            _require(isinstance(stmt, ast.AugAssign))
            key = _name(stmt.target)
            _require(key in available and key not in moving)
            sign, amount = _increment(stmt, key)
            moving.add(key)
            self.steps.append((key, sign, self._bound(amount)))
        # Increments and the final adjustment cannot read a changing
        # variable. Updates occur after the charge, with no feedback.
        _require(all(step not in moving for _,_,step in self.steps))
        self.after = _expression(result, (available - moving) | {self.total}, None)
        available.remove(self.total)
        available.add(counter)
        self.variable = counter
        self.lines = []
        for stmt in body[:split]:
            key, value = _set(stmt)
            self._fresh(key)
            _require(key not in available and key != self.total)
            self.lines.append((key, _expression(value, available, None)))
            available.add(key)
        if isinstance(term, ast.BinOp) and isinstance(term.op, ast.FloorDiv):
            self.divisor = self._bound(term.right)
            _require(self.divisor not in moving)
            self.charge = _expression(term.left, available, None)
            self.kind = "packs"
        else:
            self.charge = _expression(term, available, None)
            self.kind = "counters"

    def _prepare(self, env):
        if self.kind == "serials":
            first = _scalar(self.first, env)
            stop = _sum(_scalar(v, env) for v in self.ends)
            prices = tuple(env[self.tables[0]])
            _require(0 <= first and stop-first > plan._SMALL and len(prices) == 10
                     and all(type(x) is int and abs(x) <= 10**6 for x in prices))
            return self.kind, (first, stop, prices)
        n = _scalar(self.size, env)
        if n <= plan._SMALL:
            return None
        if self.kind == "clocks":
            def clock(spec):
                step, marks, sign, offset = spec
                return _scalar(step, env), _scalar(marks, env), sign * _scalar(offset, env)
            (a, m, u), (b, other, v) = map(clock, self.parts)
            _require(m == other and m > 0 and a > 0 and b > 0)
            return self.kind, (n, a, b, m, u, v, self.equal)
        if self.kind == "changes":
            from .walk import _validate
            start = _scalar(self.start, env)
            fee = self.sign * _scalar(self.fee, env)
            _require(abs(fee) <= 10**6)
            links, labels = (tuple(env[t]) for t in self.tables)
            _validate(links, labels, ((start,n),))
            return self.kind, (links, labels, self.equal, fee, start, n)
        if self.kind == "capacity":
            divisor = _scalar(self.bottom, env)
            _require(divisor > 0)
            cut = min(n, max(0, _scalar(self.top, env) // divisor))
            requests = tuple(env[self.tables[0]])
            _require(len(requests) == _scalar(self.period, env) and requests
                     and all(type(x) is int and abs(x) <= 10**6 for x in requests))
            start = _scalar(self.offset, env)
            old, new = _scalar(self.old, env), _scalar(self.new, env)
            return self.kind, (n, cut, requests, start, old, new, self.sign)

        from ._loop_charges import _poly, _horner
        terms = {k:(v,) for k,v in env.items()}
        for key, expr in self.setup:
            terms[key] = _poly(expr, terms, True)
        initial, = terms[self.total]
        terms[self.total] = (0,1)
        final = _poly(self.after, terms, True)
        _require(len(final) <= 2)
        scale = final[1] if len(final) == 2 else 0
        constant = final[0] + initial * scale
        terms[self.variable] = (0,1)
        for key, sign, amount in self.steps:
            terms[key] = (terms[key][0], sign * _scalar(amount, env))
        for key, expr in self.lines:
            terms[key] = _poly(expr, terms, True)
        fee = _poly(self.charge, terms, True)
        if self.kind == "packs":
            denominator = _scalar(self.divisor, env)
            _require(denominator > 0 and len(fee) <= 2)
            charge = (fee[1] if len(fee) == 2 else 0, fee[0], denominator)
        else:
            charge = _horner(fee)
        return self.kind, (n, charge, constant, scale * self.sign)
