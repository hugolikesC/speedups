"""Recognise a restricted, source-backed integer reduction. Never run its source."""
try:
    import _ast as ast
except ImportError:
    import ast
from builtins import range as _range, sum as _sum
import os
import stat

_LIMIT = 10**15
_FILE_LIMIT = 512 * 1024
_SMALL = 384
_BINARY = {ast.Add:"+", ast.Sub:"-", ast.Mult:"*", ast.Pow:"**", ast.FloorDiv:"//"}
_COMPARE = {ast.Lt:"<", ast.LtE:"<=", ast.Gt:">", ast.GtE:">=", ast.Eq:"==", ast.NotEq:"!="}


def _require(test):
    if not test:
        raise ValueError("not a simple integer reduction")


def _literal(node):
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _literal(node.operand)
        return -value if isinstance(node.op, ast.USub) else value
    _require(isinstance(node, ast.Constant) and type(node.value) is int and abs(node.value) <= _LIMIT)
    return node.value


def _parse(source, filename, mode):
    return compile(source,filename,mode,flags=ast.PyCF_ONLY_AST,dont_inherit=True)


def _walk(node):
    # The parsed function is small and has no user-defined syntax nodes.
    pending = [node]
    while pending:
        item = pending.pop()
        yield item
        for name in item._fields:
            v = getattr(item,name,None)
            if isinstance(v,ast.AST):
                pending.append(v)
            elif type(v) is list:
                pending.extend(x for x in v if isinstance(x,ast.AST))


def _syntax(code):
    # A stale source file could describe different code. Only its module-level
    # function at the expected line is considered. Its instructions, constants
    # and lookup tables must still match the loaded implementation below.
    path = code.co_filename
    _require(type(path) is str and path.endswith(".py"))
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as f:
        info = os.fstat(f.fileno())
        _require(stat.S_ISREG(info.st_mode) and info.st_size <= _FILE_LIMIT)
        source = f.read(_FILE_LIMIT + 1)
    _require(len(source) <= _FILE_LIMIT)
    first_line = code.co_firstlineno
    tree = None
    # Parsing thousands of unrelated definitions can dominate the very first
    # call. Try a bounded excerpt on larger modules. Normalise only the line
    # number used to find the node. analyse() still compares the loaded code.
    if len(source) >= 4096 and len(code.co_code) <= 8192:
        from ._loop_excerpt import extract
        last = max((n for _, _, n in code.co_lines() if n is not None), default=first_line)
        piece = extract(source, first_line, code.co_name, last)
        if piece is not None:
            try:
                candidate = _parse(piece, path, "exec")
            except (SyntaxError, ValueError, TypeError, RecursionError, OverflowError):
                pass
            else:
                if (len(candidate.body) == 1 and isinstance(candidate.body[0], ast.FunctionDef)
                        and candidate.body[0].name == code.co_name and candidate.body[0].lineno == 1
                        and not candidate.body[0].decorator_list):
                    tree, first_line = candidate, 1
    if tree is None:
        tree = _parse(source, path, "exec")
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or node.name != code.co_name:
            continue
        line = node.decorator_list[0].lineno if node.decorator_list else node.lineno
        if line == first_line:
            _require(not getattr(node, "type_params", None))
            # Defaults are taken from the current function on every call.
            # The header is never executed and its expressions are unnecessary.
            node.decorator_list = []
            node.returns = None
            node.args.defaults = []
            node.args.kw_defaults = [None]*len(node.args.kwonlyargs)
            for arg in node.args.args + node.args.posonlyargs + node.args.kwonlyargs:
                arg.annotation = None
            return node
    raise ValueError("source is unavailable")


def _same_code(node, code):
    module = ast.Module(body=[node], type_ignores=[])
    compiled = compile(module, code.co_filename, "exec", dont_inherit=True)
    functions = [x for x in compiled.co_consts if type(x) is type(code)]
    if len(functions) != 1:
        return False
    return _identical(code, functions[0])


def _identical(code, other):
    # A generator expression contains its own executable code object.
    # An unchanged outer function need not imply an unchanged term.
    if (code.co_flags ^ other.co_flags) & (4 | 8 | 32 | 128 | 256 | 512):
        return False
    for field in ("co_code","co_names","co_varnames","co_freevars","co_cellvars",
                  "co_argcount","co_posonlyargcount","co_kwonlyargcount","co_stacksize",
                  "co_exceptiontable"):
        if getattr(code, field, None) != getattr(other, field, None):
            return False
    # False equals 0 and 1.0 equals 1 in Python. Neither is interchangeable
    # with an integer in the reduction. Keep the constant types explicit.
    if len(code.co_consts) != len(other.co_consts):
        return False
    for a,b in zip(code.co_consts, other.co_consts):
        if type(a) is not type(b):
            return False
        if type(a) is type(code):
            if not _identical(a, b):
                return False
        elif type(a) not in (str,int,type(None)) or a != b:
            return False
    return True


class _Loop:
    def __init__(self, code, node):
        self.code = code
        self.names = code.co_varnames[:code.co_argcount + code.co_kwonlyargcount]
        _require("range" not in code.co_varnames and 0 < len(self.names) <= 62)
        self.environment = {k:f"p{i}" for i,k in enumerate(self.names)}
        self.indices = {k:i for i,k in enumerate(self.names)}
        self.aliases = {k:(i,0) for k,i in self.indices.items()}
        self.bounds = []
        self.divisors = []
        self.uses_sum = self.ordered = False
        self.remainders = {}
        self.residue_limits = []
        first = node.body[0]
        doc = (isinstance(first,ast.Expr) and isinstance(first.value,ast.Constant)
               and type(first.value.value) is str)
        body = node.body[1:] if doc else node.body
        if len(body) == 3:
            _require(not code.co_cellvars)
            self._ordinary(body)
        elif len(body) == 1:
            from ._loop_forms import generator
            self.source = generator(self, body[0])
        else:
            _require(not code.co_cellvars and len(body) in (4, 5))
            from ._loop_forms import running
            self.source = running(self, body)
        _require(len(self.source) <= 1024)
        # Only names that survive local substitution belong to the formula.
        tree = _parse(self.source,"<sum>","eval")
        tags = {t.id for t in _walk(tree) if isinstance(t,ast.Name)}
        # A normalised charge containing a floor or filter still needs
        # the formula reader. Retain syntax only for polynomial candidates.
        self.plain = tree.body if "//" not in self.source and " if " not in self.source else None
        self.arguments = [(f"p{i}",i) for i in _range(len(self.names)) if f"p{i}" in tags]

    def _ordinary(self, body):
        _require(len(body) == 3)
        start, loop, end = body
        self.target = self._assignment(start)
        _require(self.target not in self.environment)
        self.initial = _literal(start.value)
        _require(isinstance(end, ast.Return) and isinstance(end.value, ast.Name)
                 and end.value.id == self.target)
        first = self._axis(loop, "x")
        ranges = " for x in range(n)"
        if len(first) == 1 and isinstance(first[0], ast.For):
            first = self._axis(first[0], "y")
            ranges += " for y in range(h)"
        local = set()
        for a in first[:-1]:
            name = self._assignment(a)
            _require(name != self.target and (name in local or name not in self.environment))
            term = self._expr(a.value)
            if isinstance(a.value,ast.Name) and a.value.id in self.aliases:
                self.aliases[name] = self.aliases[a.value.id]
            elif isinstance(a.value,ast.Constant):
                self.aliases[name] = (None,_literal(a.value))
            else:
                self.aliases.pop(name,None)
            self.environment[name] = term
            local.add(name)
        last = first[-1]
        suffix = ""
        if isinstance(last, ast.If):
            _require(len(last.body)==1 and len(last.orelse)<=1)
            test = self._condition(last.test)
            charge = self._update(last.body[0])
            if last.orelse:
                _require(len(self.bounds) == 1)
                other = self._update(last.orelse[0])
                charge = f"({charge} if {test} else {other})"
            else:
                suffix = " if " + test
        else:
            charge = self._update(last)
        self.source = "sum(" + charge + ranges + suffix + ")"

    @staticmethod
    def _assignment(node):
        if isinstance(node,ast.AnnAssign):
            _require(node.simple and node.value is not None)
            target = node.target
        else:
            _require(isinstance(node,ast.Assign) and len(node.targets)==1)
            target = node.targets[0]
        _require(isinstance(target,ast.Name))
        return target.id

    def _bound(self, node):
        if isinstance(node, ast.Name):
            _require(node.id in self.aliases)
            return self.aliases[node.id]
        return None,_literal(node)

    def _axis(self, loop, name):
        _require(isinstance(loop,ast.For) and not loop.orelse and isinstance(loop.target,ast.Name))
        target = loop.target.id
        # The outer range is evaluated before its first target assignment.
        # An inner range is evaluated again on every outer iteration.
        _require(target != self.target and (name=="x" or target not in self.environment))
        call = loop.iter
        _require(isinstance(call,ast.Call) and not call.keywords and 1 <= len(call.args) <= 3
                 and isinstance(call.func,ast.Name) and call.func.id == "range")
        # The counted form range(start, start + count) always spans
        # abs(count) or fewer positions. Requiring the very same start
        # keeps the short-call bound in loops._short valid. No expression
        # other than one addition or subtraction is evaluated here.
        sign = 0
        if len(call.args) >= 2 and isinstance(call.args[1],ast.BinOp):
            start = self._bound(call.args[0])
            stop = call.args[1]
            _require(isinstance(stop.op,(ast.Add,ast.Sub)))
            left, right = self._bound(stop.left), self._bound(stop.right)
            if isinstance(stop.op,ast.Add) and right == start:
                left, right = right, left
            _require(left == start)
            sign = 1 if isinstance(stop.op,ast.Add) else -1
            bounds = [start,right]
            if len(call.args) == 3:
                bounds.append(self._bound(call.args[2]))
        else:
            bounds = [self._bound(v) for v in call.args]
        if len(bounds)==1:
            bounds.insert(0,(None,0))
        if len(bounds)==2:
            bounds.append((None,1))
        self.bounds.append((bounds,sign))
        value = name
        if bounds[2] != (None,1):
            # Use the low endpoint and positive spacing. The original high
            # starting value may also appear independently in the charge.
            value = f"(base{name}+(step{name}*{name}))"
        elif bounds[0] != (None,0):
            index,number = bounds[0]
            start = str(number) if index is None else f"p{index}"
            value = f"({start}+{value})"
        self.aliases.pop(target,None)
        self.environment[target] = value
        return loop.body

    def _expr(self, node, depth=0):
        _require(depth<32)
        if isinstance(node,ast.Name):
            _require(node.id in self.environment)
            return self.environment[node.id]
        if isinstance(node,ast.Constant):
            return str(_literal(node))
        if isinstance(node,ast.UnaryOp):
            _require(isinstance(node.op,(ast.UAdd,ast.USub)))
            sign = "-" if isinstance(node.op,ast.USub) else "+"
            return f"({sign}{self._expr(node.operand,depth+1)})"
        _require(isinstance(node,ast.BinOp) and
                 (type(node.op) in _BINARY or isinstance(node.op,ast.Mod)))
        a = self._expr(node.left,depth+1)
        if isinstance(node.op,ast.Pow):
            power = _literal(node.right)
            _require(power in (2,3))
            b = str(power)
        elif isinstance(node.op,(ast.FloorDiv,ast.Mod)):
            # Even an unused local assignment can raise on division by zero.
            bound = self._bound(node.right)
            self.divisors.append(bound)
            i,v = bound
            b = str(v) if i is None else f"p{i}"
        else:
            b = self._expr(node.right,depth+1)
        if isinstance(node.op,ast.Mod):
            # x % m = x - m*(x // m) for every signed integer and m>0.
            text = f"({a}-({b}*({a}//{b})))"
            self.remainders[text] = a, b, bound
        else:
            text = f"({a}{_BINARY[type(node.op)]}{b})"
        _require(len(text)<=1024)
        return text

    def _condition(self, node):
        if isinstance(node,ast.BoolOp) and isinstance(node.op,ast.And):
            _require(len(self.bounds)==2)
            return "("+" and ".join(self._condition(t) for t in node.values)+")"
        _require(isinstance(node,ast.Compare) and (len(node.ops)==1 or len(self.bounds)==2))
        left = self._expr(node.left)
        if left in self.remainders and len(node.ops) == 1:
            return self._window(left, node.ops[0], node.comparators[0])
        tests = []
        for op,rhs in zip(node.ops,node.comparators):
            _require(type(op) in _COMPARE)
            right = self._expr(rhs)
            tests.append(left+_COMPARE[type(op)]+right)
            left = right
        return " and ".join(tests)

    def _window(self, left, op, rhs):
        a, m, modulus = self.remainders[left]
        limit = self._bound(rhs)
        threshold = self._expr(rhs)
        _require(type(op) in _COMPARE)
        # For remainder r, r < c iff floor(a/m) > floor((a-c)/m).
        # The inequality is valid even when c lies outside the period.
        b = f"({a}-{threshold})"
        if isinstance(op, (ast.Eq, ast.NotEq)):
            # Equality is a single jump, valid only for 0 <= c < m.
            self.residue_limits.append((limit, modulus))
            a = b
            b = f"({b}-1)"
        elif isinstance(op, (ast.LtE, ast.Gt)):
            b = f"({b}-1)"
        relation = ">" if isinstance(op, (ast.Lt,ast.LtE,ast.Eq)) else "<="
        return f"({a}//{m}){relation}({b}//{m})"

    def _update(self,node):
        _require(isinstance(node,ast.AugAssign) and isinstance(node.target,ast.Name)
                 and node.target.id==self.target and isinstance(node.op,(ast.Add,ast.Sub)))
        term = self._expr(node.value)
        return f"(-{term})" if isinstance(node.op,ast.Sub) else term

    def _bind(self,fn,args,kwargs):
        count = len(self.names)
        positional = self.code.co_argcount
        if len(args)>positional:
            return None
        if not kwargs and len(args)==count:
            return args
        values = list(args)+[None]*(count-len(args))
        for name,value in kwargs.items():
            if type(name) is not str or name not in self.indices:
                return None
            i = self.indices[name]
            if i < len(args) or i < self.code.co_posonlyargcount:
                return None
            values[i] = value
        defaults = fn.__defaults__
        if defaults is None:
            defaults = ()
        if type(defaults) is not tuple or len(defaults)>positional:
            return None
        for i in _range(len(args),positional):
            if self.names[i] not in kwargs:
                if i < positional-len(defaults):
                    return None
                values[i] = defaults[i-positional]
        for i in _range(positional,count):
            key = self.names[i]
            if key not in kwargs:
                other = fn.__kwdefaults__
                if type(other) is not dict or key not in other:
                    return None
                values[i] = other[key]
        return values

    def prepare(self,fn,args,kwargs):
        if fn.__code__ is not self.code or type(fn.__globals__) is not dict or type(fn.__builtins__) is not dict:
            return None
        if fn.__globals__.get("range",fn.__builtins__.get("range")) is not _range:
            return None
        if self.uses_sum and fn.__globals__.get("sum", fn.__builtins__.get("sum")) is not _sum:
            return None
        values = self._bind(fn,args,kwargs)
        if values is None or any(type(v) is not int or abs(v)>_LIMIT for v in values):
            return None
        for i,v in self.divisors:
            if (v if i is None else values[i])<=0:
                return None
        for (i,v),(j,m) in self.residue_limits:
            if not 0 <= (v if i is None else values[i]) < (m if j is None else values[j]):
                return None
        params = {name:values[i] for name,i in self.arguments}
        visits = 1
        reverse = []
        try:
            for name,var,(axis,sign) in zip(("n","h"),"xy",self.bounds):
                (i,a),(j,b),(k,d) = axis
                start = a if i is None else values[i]
                stop = b if j is None else values[j]
                step = d if k is None else values[k]
                if sign:
                    stop = start + sign*stop
                    if abs(stop) > _LIMIT:
                        return None
                positions = _range(start,stop,step)
                size = len(positions)
                if size>_LIMIT:
                    return None
                params[name] = size
                if axis[2] != (None,1) and ("base"+var) in self.source:
                    # Each update adds an exact integer independent of every
                    # other update. Only the order of the terms changes.
                    lo = positions[-1] if size and positions.step<0 else positions.start
                    params["base"+var] = lo
                    params["step"+var] = abs(positions.step) if size>=2 else 1
                    if size>=2 and positions.step<0:
                        if self.ordered:
                            # A running counter uses the ordinal, even when the
                            # range target decreases. Never reverse just one.
                            params["base"+var] = positions.start
                            params["step"+var] = positions.step
                        else:
                            reverse.append((var,positions.start,positions.step))
                visits *= size
            if max(visits,params["n"]) <= _SMALL:
                return None
            # A large origin or weight is a hint to check the polynomial
            # first. Sizes alone say nothing about its coefficients.
            if self.plain is not None and any(
                    abs(v) > 10**6 for k,v in params.items() if k not in ("n","h")):
                from ._loop_powers import direct
                request = direct(self.plain, params, reverse)
                if request is not None:
                    return request
            from .formula import _read
            try:
                return _read(self.source,params)
            except ValueError:
                # If the expression measures distance from a high endpoint,
                # the original orientation can have smaller coefficients.
                for mask in _range(1,1<<len(reverse)):
                    other = params.copy()
                    for bit,(var,first,step) in enumerate(reverse):
                        if mask & (1<<bit):
                            other["base"+var] = first
                            other["step"+var] = step
                    try:
                        return _read(self.source,other)
                    except ValueError:
                        pass
                if self.plain is None:
                    return None
                from ._loop_powers import read
                return read(self.plain, params)
        except (ValueError,TypeError,OverflowError,RecursionError):
            return None


def analyse(fn):
    code = fn.__code__
    _require(not code.co_freevars)
    # Exclude varargs, kwargs, generators, coroutines and async generators.
    _require(not code.co_flags & (4 | 8 | 32 | 128 | 256 | 512))
    node = _syntax(code)
    _require(sum(1 for _ in _walk(node)) <= 450)
    try:
        plan = _Loop(code,node)
    except (ValueError, TypeError):
        try:
            _require("min" not in code.co_names)
            from ._loop_routes import Routes
            plan = Routes(code, node)
        except (ValueError, TypeError):
            from ._loop_series import Series
            plan = Series(code, node)
    _require(_same_code(node,code))
    return plan
