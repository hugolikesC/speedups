"""Translate one bounded Python-style total into a plain arithmetic request."""
import ast
import keyword

LIMIT = 10**15
ORDER = tuple((k-j,j) for k in range(4) for j in range(k+1))
OPS = {ast.Eq:"==", ast.NotEq:"!=", ast.Gt:">", ast.Lt:"<", ast.GtE:">=", ast.LtE:"<="}
X, Y, ONE = (1,0), (0,1), (0,0)


def _call(t, name):
    return (isinstance(t,ast.Call) and isinstance(t.func,ast.Name) and t.func.id == name
            and not t.keywords and len(t.args) == 1)


def _combine(a,b,sign=1):
    out = a.copy()
    for k,v in b.items():
        out[k] = out.get(k,0)+sign*v
    return _bounded(out)


def _multiply(a,b):
    out = {}
    for (i,j),u in a.items():
        for (p,q),v in b.items():
            if i+j+p+q > 3:
                raise ValueError("arithmetic degree exceeds three")
            k = i+p,j+q
            out[k] = out.get(k,0)+u*v
    return _bounded(out)


def _bounded(poly):
    if any(abs(v) > 10**60 for v in poly.values()):
        raise ValueError("oversized intermediate")
    return {k:v for k,v in poly.items() if v}


def read(source, params):
    if type(source) is not str or type(params) is not dict:
        raise TypeError("use a plain source string and parameter dictionary")
    if not 1 <= len(source) <= 1024 or not source.isascii():
        raise ValueError("use 1 to 1024 ASCII characters")
    if any(not (ch.isalnum() or ch in " _()+-*/<>=!") for ch in source):
        raise ValueError("unexpected character")
    if not 1 <= len(params) <= 64:
        raise ValueError("use 1 to 64 parameters")
    for k,v in params.items():
        if type(k) is not str or type(v) is not int:
            raise TypeError("use plain names and integers")
        if not 1 <= len(k) <= 64 or not k.isascii() or not k[0].isalpha() or not k.isidentifier():
            raise ValueError("bad parameter name")
        if keyword.iskeyword(k) or k in ("x","y","sum","range","None","False","True"):
            raise ValueError("reserved parameter name")
        if abs(v) > LIMIT:
            raise ValueError("parameter exceeds 10**15 in magnitude")
    source = source.strip(" ")
    try:
        root = ast.parse(source,mode="eval").body
    except (SyntaxError,ValueError,RecursionError,OverflowError):
        raise ValueError("invalid formula") from None
    if not _call(root,"sum") or not isinstance(root.args[0],ast.GeneratorExp):
        raise ValueError("expected sum of a generator")
    gen = root.args[0]
    dims = len(gen.generators)
    if dims not in (1,2):
        raise ValueError("expected one or two ranges")
    used = set()
    for i,loop in enumerate(gen.generators):
        name = ("n","h")[i]
        if (loop.is_async or not isinstance(loop.target,ast.Name) or loop.target.id != "xy"[i]
                or not _call(loop.iter,"range") or not isinstance(loop.iter.args[0],ast.Name)
                or loop.iter.args[0].id != name or name not in params or params[name] < 0):
            raise ValueError("expected x in range(n), optionally followed by y in range(h)")
        used.add(name)
    if any(loop.ifs for loop in gen.generators[:-1]) or len(gen.generators[-1].ifs) > 1:
        raise ValueError("only one final filter is supported")
    cond = gen.generators[-1].ifs[0] if gen.generators[-1].ifs else None
    charge,other = gen.elt,None
    if isinstance(charge,ast.IfExp):
        if cond is not None or dims != 1:
            raise ValueError("unexpected conditional charge")
        cond, charge, other = charge.test, charge.body, charge.orelse
    line = None
    count = 0

    def number(node):
        if isinstance(node,ast.Name) and node.id in params:
            used.add(node.id)
            return params[node.id]
        if isinstance(node,ast.Constant) and type(node.value) is int:
            token = source[node.col_offset:node.end_col_offset]
            if token.isdecimal() and (len(token)==1 or token[0]!="0") and node.value<=LIMIT:
                return node.value
        raise ValueError("expected a parameter or a small decimal literal")

    def floor(node,depth):
        if not isinstance(node,ast.BinOp) or not isinstance(node.op,ast.FloorDiv):
            raise ValueError("expected one rounded line on each side")
        p = poly(node.left,"line",depth+1)
        d = number(node.right)
        if d < 1 or any(k not in (ONE,X) or abs(v)>LIMIT for k,v in p.items()):
            raise ValueError("invalid rounded line")
        return p.get(X,0),p.get(ONE,0),d

    def poly(node,kind,depth=1):
        nonlocal count,line
        count += 1
        if depth > 32 or count > 320:
            raise ValueError("formula is too complex")
        if isinstance(node,ast.Name):
            if node.id == "x":
                return {X:1}
            if node.id == "y" and dims == 2:
                return {Y:1}
        if isinstance(node,(ast.Constant,ast.Name)):
            v = number(node)
            return {ONE:v} if v else {}
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)):
            p = poly(node.operand,kind,depth+1)
            return {k:-v for k,v in p.items()} if isinstance(node.op,ast.USub) else p
        if not isinstance(node,ast.BinOp):
            raise ValueError("unsupported arithmetic")
        op = type(node.op)
        if op == ast.FloorDiv and kind == "charge" and dims == 1:
            exact = floor(node,depth)
            if line is not None and line != exact:
                raise ValueError("charge depends on a different rounded line")
            line = exact
            return {Y:1}
        p = poly(node.left,kind,depth+1)
        if op == ast.Pow:
            if not isinstance(node.right,ast.Constant) or number(node.right) not in (2,3):
                raise ValueError("only square and cube powers are allowed")
            square = _multiply(p,p)
            return square if node.right.value == 2 else _multiply(square,p)
        if op not in (ast.Add,ast.Sub,ast.Mult):
            raise ValueError("unsupported binary operator")
        q = poly(node.right,kind,depth+1)
        if op == ast.Mult:
            return _multiply(p,q)
        return _combine(p,q,-1 if op == ast.Sub else 1)

    def comparison(t):
        if not isinstance(t,ast.Compare) or len(t.ops) != 1 or type(t.ops[0]) not in OPS:
            raise ValueError("use a single comparison")
        return OPS[type(t.ops[0])],t.left,t.comparators[0]

    def weights(node):
        p = {} if node is None else poly(node,"charge")
        if any(abs(v)>10**6 for v in p.values()):
            raise ValueError("coefficient magnitude exceeds one million")
        return tuple(p.get(k,0) for k in ORDER)

    def grid_test(t,rules,depth=0):
        if depth > 24:
            raise ValueError("deep conjunction")
        if isinstance(t,ast.BoolOp) and isinstance(t.op,ast.And):
            for part in t.values:
                grid_test(part,rules,depth+1)
            return
        op,a,b = comparison(t)
        p = _combine(poly(a,"rule"),poly(b,"rule"),-1)
        if any(k not in (ONE,X,Y) for k in p) or op == "!=":
            raise ValueError("use an affine grid bound")
        u,v,w = p.get(X,0),p.get(Y,0),-p.get(ONE,0)
        if op in ("<","<=","=="):
            rules.append((u,v,w-(op=="<")))
        if op in (">",">=","=="):
            rules.append((-u,-v,-w-(op==">")))
        if len(rules)>48 or abs(u)>LIMIT or abs(v)>LIMIT or abs(rules[-1][2])>10**30:
            raise ValueError("grid bound is outside limits")

    n = params["n"]
    if dims == 2:
        rules = []
        if cond is not None:
            grid_test(cond,rules)
        result = "grid", (n,params["h"],tuple(rules),weights(charge))
    elif cond is None:
        c = weights(charge)
        result = "rounded", (n,*(line or (0,0,1)),c)
    else:
        op,a,b = comparison(cond)
        if isinstance(a,ast.BinOp) and isinstance(a.op,ast.FloorDiv):
            line = floor(a,1)
            right = floor(b,1)
            result = "paired", (n,line,op,right,weights(charge),weights(other))
        else:
            p = _combine(poly(a,"test"),poly(b,"test"),-1)
            if any(j or i>2 or abs(v)>10**30 for (i,j),v in p.items()):
                raise ValueError("expected a quadratic test in x")
            yes,no = weights(charge),weights(other)
            if line:
                raise ValueError("use a paired test for rounded charges")
            def horner(c):
                out = c[6]
                for i in (3,1,0):
                    if out:
                        out = ("*",out,"x")
                        if c[i]:
                            out = ("+",out,c[i])
                    else:
                        out = c[i]
                return out
            result = "rate", (n, ("if",op,p.get((2,0),0),p.get(X,0),p.get(ONE,0),horner(yes),horner(no)))
    if used != params.keys():
        raise ValueError("unused parameter")
    return result
