"""Recognise a restricted, source-backed integer reduction. Never run its source."""
import ast
from builtins import range as _range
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
    tree = ast.parse(source.decode("utf-8-sig"), filename=path)
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or node.name != code.co_name:
            continue
        line = node.decorator_list[0].lineno if node.decorator_list else node.lineno
        if line == code.co_firstlineno:
            _require(not getattr(node, "type_params", None))
            # Defaults are taken from the current function on every call.
            # The header is never executed and its expressions are unnecessary.
            node.decorator_list = []
            node.returns = None
            node.args.defaults = []
            for arg in node.args.args + node.args.posonlyargs:
                arg.annotation = None
            return node
    raise ValueError("source is unavailable")


def _same_code(node, code):
    module = ast.Module(body=[node], type_ignores=[])
    compiled = compile(module, code.co_filename, "exec", dont_inherit=True)
    functions = [x for x in compiled.co_consts if type(x) is type(code)]
    if len(functions) != 1:
        return False
    other = functions[0]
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
        if type(a) not in (str,int,type(None)) or type(a) is not type(b) or a != b:
            return False
    return True


class _Loop:
    def __init__(self, code, node):
        self.code = code
        self.names = code.co_varnames[:code.co_argcount]
        _require("range" not in code.co_varnames and 0 < len(self.names) <= 62)
        self.environment = {k:f"p{i}" for i,k in enumerate(self.names)}
        self.indices = {k:i for i,k in enumerate(self.names)}
        self.bounds = []
        self.divisors = []
        body = node.body[1:] if ast.get_docstring(node, clean=False) is not None else node.body
        _require(len(body) == 3)
        start, loop, end = body
        _require(isinstance(start, ast.Assign) and len(start.targets) == 1
                 and isinstance(start.targets[0], ast.Name))
        self.target = start.targets[0].id
        _require(self.target not in self.environment)
        self.initial = _literal(start.value)
        _require(isinstance(end, ast.Return) and isinstance(end.value, ast.Name)
                 and end.value.id == self.target)
        first = self._axis(loop, "x")
        ranges = " for x in range(n)"
        if len(first) == 1 and isinstance(first[0], ast.For):
            first = self._axis(first[0], "y")
            ranges += " for y in range(h)"
        for a in first[:-1]:
            _require(isinstance(a, ast.Assign) and len(a.targets) == 1 and isinstance(a.targets[0], ast.Name))
            name = a.targets[0].id
            _require(name != self.target and name not in self.environment)
            self.environment[name] = self._expr(a.value)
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
        _require(len(self.source) <= 1024)
        # Only names that survive local substitution belong to the formula.
        tags = {t.id for t in ast.walk(ast.parse(self.source,mode="eval")) if isinstance(t,ast.Name)}
        self.arguments = [(f"p{i}",i) for i in _range(len(self.names)) if f"p{i}" in tags]

    def _bound(self, node):
        if isinstance(node, ast.Name):
            _require(node.id in self.indices)
            return self.indices[node.id],0
        return None,_literal(node)

    def _axis(self, loop, name):
        _require(isinstance(loop,ast.For) and not loop.orelse and isinstance(loop.target,ast.Name))
        target = loop.target.id
        _require(target != self.target and target not in self.environment)
        call = loop.iter
        _require(isinstance(call,ast.Call) and not call.keywords and 1 <= len(call.args) <= 3
                 and isinstance(call.func,ast.Name) and call.func.id == "range")
        bounds = [self._bound(v) for v in call.args]
        if len(bounds)==1:
            bounds.insert(0,(None,0))
        if len(bounds)==2:
            bounds.append((None,1))
        self.bounds.append(bounds)
        def text(pair):
            index,value = pair
            return str(value) if index is None else f"p{index}"
        value = name
        if bounds[2] != (None,1):
            value = f"({text(bounds[2])}*{value})"
        if bounds[0] != (None,0):
            value = f"({text(bounds[0])}+{value})"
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
        _require(isinstance(node,ast.BinOp) and type(node.op) in _BINARY)
        if isinstance(node.op,ast.Pow):
            _require(isinstance(node.right,ast.Constant) and _literal(node.right) in (2,3))
        elif isinstance(node.op,ast.FloorDiv):
            # Even an unused local assignment can raise on division by zero.
            self.divisors.append(self._bound(node.right))
        a = self._expr(node.left,depth+1)
        b = self._expr(node.right,depth+1)
        text = f"({a}{_BINARY[type(node.op)]}{b})"
        _require(len(text)<=1024)
        return text

    def _condition(self, node):
        if isinstance(node,ast.BoolOp) and isinstance(node.op,ast.And):
            _require(len(self.bounds)==2)
            return "("+" and ".join(self._condition(t) for t in node.values)+")"
        _require(isinstance(node,ast.Compare) and len(node.ops)==1 and type(node.ops[0]) in _COMPARE)
        return self._expr(node.left) + _COMPARE[type(node.ops[0])] + self._expr(node.comparators[0])

    def _update(self,node):
        _require(isinstance(node,ast.AugAssign) and isinstance(node.target,ast.Name)
                 and node.target.id==self.target and isinstance(node.op,(ast.Add,ast.Sub)))
        term = self._expr(node.value)
        return f"(-{term})" if isinstance(node.op,ast.Sub) else term

    def _bind(self,fn,args,kwargs):
        count = len(self.names)
        if len(args)>count:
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
        defaults = fn.__defaults__ or ()
        if type(defaults) is not tuple or len(defaults)>count:
            return None
        for i in _range(len(args),count):
            if self.names[i] not in kwargs:
                if i < count-len(defaults):
                    return None
                values[i] = defaults[i-count]
        return values

    def prepare(self,fn,args,kwargs):
        if fn.__code__ is not self.code or type(fn.__globals__) is not dict or type(fn.__builtins__) is not dict:
            return None
        if fn.__globals__.get("range",fn.__builtins__.get("range")) is not _range:
            return None
        values = self._bind(fn,args,kwargs)
        if values is None or any(type(v) is not int or abs(v)>_LIMIT for v in values):
            return None
        for i,v in self.divisors:
            if (v if i is None else values[i])<=0:
                return None
        params = {name:values[i] for name,i in self.arguments}
        visits = 1
        try:
            for name,axis in zip(("n","h"),self.bounds):
                size = len(_range(*(v if i is None else values[i] for i,v in axis)))
                if size>_LIMIT:
                    return None
                params[name] = size
                visits *= size
            if visits <= _SMALL:
                return None
            from .formula import _read
            return _read(self.source,params)
        except (ValueError,TypeError,OverflowError,RecursionError):
            return None


def analyse(fn):
    code = fn.__code__
    _require(not code.co_freevars and not code.co_cellvars and not code.co_kwonlyargcount)
    # Exclude varargs, kwargs, generators, coroutines and async generators.
    _require(not code.co_flags & (4 | 8 | 32 | 128 | 256 | 512))
    node = _syntax(code)
    _require(sum(1 for _ in ast.walk(node)) <= 450)
    plan = _Loop(code,node)
    _require(_same_code(node,code))
    return plan
