"""Parse one restricted sum comprehension as data, without executing its text.

An example is sum(x[0]*y[1] for x in stock for y in rates if y[0]==x[2]).
Tables are immutable tuples. Rows have four plain integer fields. See the
guide for size limits and for cases where a direct loop is preferable.
"""

__all__ = ("sum_query", "sum_product", "grouped_totals")


def _plain_name(node, ast):
    if not isinstance(node, ast.Name) or not node.id[0].isalpha() or node.id=="sum":
        raise ValueError("expected a simple ASCII name distinct from sum")
    return node.id


def _parse(source):
    if type(source) is not str:
        raise TypeError("source must be a string")
    if not 1<=len(source)<=1024 or not source.isascii() or not source.isprintable() or "#" in source:
        raise ValueError("expected one printable ASCII line of at most 1024 characters")
    import ast
    try:
        call=ast.parse(source.strip(), mode="eval").body
    except (SyntaxError, RecursionError, ValueError) as exc:
        raise ValueError("invalid expression") from exc
    if (not isinstance(call,ast.Call) or not isinstance(call.func,ast.Name)
            or call.func.id!="sum" or len(call.args)!=1 or call.keywords
            or not isinstance(call.args[0],ast.GeneratorExp)):
        raise ValueError("expected sum of one generator expression")
    comp=call.args[0]
    if not 1<=len(comp.generators)<=8:
        raise ValueError("expected 1 to 8 tables")
    names=[]
    rows={}
    edges=[]

    def literal(node):
        if (not isinstance(node,ast.Constant) or type(node.value) is not int
                or not 0<=node.value<=1000000):
            raise ValueError("expected an integer literal from 0 to 1000000")
        return node.value

    def field(node):
        if not isinstance(node,ast.Subscript):
            raise ValueError("expected a row field")
        name=_plain_name(node.value,ast)
        k=literal(node.slice)
        if k>=4 or name not in rows:
            raise ValueError("unknown row name or field")
        return rows[name],k

    comparisons={ast.Eq:"==",ast.NotEq:"!=",ast.Lt:"<",ast.LtE:"<=",ast.Gt:">",ast.GtE:">="}
    flip={"==":"==","!=":"!=","<":">","<=":">=",">":"<",">=":"<="}
    for i,gen in enumerate(comp.generators):
        name=_plain_name(gen.iter,ast)
        row=_plain_name(gen.target,ast)
        if (gen.is_async or name==row or name in rows or name in names or row in names
                or row in rows or len(gen.ifs)>(1 if i else 0)):
            raise ValueError("expected distinct loop names and at most one comparison per new table")
        names.append(name)
        rows[row]=i
        if not i:
            continue
        if not gen.ifs:
            edges.append((0,0,"*",0))
            continue
        comp_node=gen.ifs[0]
        if (not isinstance(comp_node,ast.Compare) or len(comp_node.ops)!=1
                or type(comp_node.ops[0]) not in comparisons):
            raise ValueError("expected one field comparison")
        op=comparisons[type(comp_node.ops[0])]
        (p,a),(q,b)=field(comp_node.left),field(comp_node.comparators[0])
        if p==i:
            p,a,q,b,op=q,b,p,a,flip[op]
        if p>=i or q!=i:
            raise ValueError("a condition must link the current row and an earlier row")
        edges.append((p,a,op,b))

    symbols={ast.Add:"+",ast.Sub:"-",ast.Mult:"*"}
    def formula(node,depth=1):
        if depth>32:
            raise ValueError("expression is too deep")
        if isinstance(node,ast.Constant):
            return literal(node)
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,ast.USub):
            return -literal(node.operand)
        if isinstance(node,ast.Subscript):
            i,k=field(node)
            return ("col",i,k)
        if isinstance(node,ast.BinOp) and type(node.op) in symbols:
            return (symbols[type(node.op)],formula(node.left,depth+1),formula(node.right,depth+1))
        raise ValueError("expected integer fields, literals and +, - or *")
    return tuple(names),tuple(edges),formula(comp.elt)


def _validate(tables, edges, group, expr, check, independent=False):
    if type(check) is not bool:
        raise TypeError("check must be a bool")
    if type(tables) is not tuple or not 1<=len(tables)<=8:
        raise ValueError("expected a tuple of 1 to 8 tables")
    if type(group) is not int or not 0<=group<4:
        raise ValueError("group must be a root field from 0 to 3")
    if not independent:
        if type(edges) is not tuple or len(edges)+1!=len(tables):
            raise ValueError("expected one edge per non-root table")
        for i,e in enumerate(edges,1):
            if type(e) is not tuple or len(e)!=4:
                raise ValueError("expected (parent, field, relation, field)")
            p,a,op,b=e
            if (type(p) is not int or not 0<=p<i or type(a) is not int or not 0<=a<4
                    or type(b) is not int or not 0<=b<4 or type(op) is not str
                    or op not in ("==","!=","<",">","<=",">=","*")):
                raise ValueError(f"invalid edge at table {i}")
    nodes=0
    limit=256 if independent else 64

    def visit(item,level):
        nonlocal nodes
        nodes+=1
        if nodes>(127 if independent else 95) or level>32:
            raise ValueError("formula is too large")
        if type(item) is int and -1000000<=item<=1000000:
            return 1
        if type(item) is not tuple or len(item)!=3 or type(item[0]) is not str:
            raise ValueError("expected an integer or a three-part formula node")
        op,a,b=item
        if op=="col":
            if type(a) is int and 0<=a<len(tables) and type(b) is int and 0<=b<4:
                return 1
            raise ValueError("invalid column reference")
        if op not in ("+","-","*"):
            raise ValueError("invalid arithmetic operator")
        x,y=visit(a,level+1),visit(b,level+1)
        terms=x*y if op=="*" else x+y
        if terms>limit:
            raise ValueError("too many terms after distribution")
        return terms

    visit(expr,1)
    maxrows=65536 if independent else 16384
    for t in tables:
        if type(t) is not tuple or len(t)>maxrows:
            raise ValueError("expected a tuple of rows within the size limit")
        if check:
            for r in t:
                if (type(r) is not tuple or len(r)!=4 or type(r[0]) is not int
                        or type(r[1]) is not int or type(r[2]) is not int or type(r[3]) is not int
                        or not -1000000<=r[0]<=1000000 or not -1000000<=r[1]<=1000000
                        or not -1000000<=r[2]<=1000000 or not -1000000<=r[3]<=1000000):
                    raise ValueError("rows must be four plain integers from -1000000 to 1000000")


def sum_product(tables, expr, *, check=True):
    """Sum an integer polynomial over every independent selection of one row per table."""
    _validate(tables, (), 0, expr, check, True)
    if not all(tables):
        return 0
    from ._moments import solve
    return solve(tables,expr)


def grouped_totals(tables, edges, group, expr, *, check=True):
    """Return exact sorted (key, count, sum) triples for all positive-count groups."""
    _validate(tables,edges,group,expr,check)
    if not all(tables):
        return ()
    from ._groups import solve
    return solve(tables,edges,group,expr)


def _query_input(source,data):
    if type(data) is not dict or any(type(k) is not str for k in data):
        raise TypeError("data must be a plain dict with string keys")
    names,edges,expr=_parse(source)
    try:
        tables=tuple(data[n] for n in names)
    except KeyError as exc:
        raise ValueError(f"missing table {exc.args[0]}") from exc
    return tables,edges,expr


def sum_query(source, data, *, check=True):
    """Read a restricted sum comprehension and compute its exact integer result.

    A formula is parsed structurally. It cannot call user functions. Supply
    a plain dict of named tables. Only check=False on prevalidated tuples
    skips walking the row fields. Syntax, formula size and tree structure
    are checked on every call.
    """
    tables,edges,expr=_query_input(source,data)
    if all(e[2]=="*" for e in edges):
        return sum_product(tables,expr,check=check)
    return sum(total for k,count,total in grouped_totals(tables,edges,0,expr,check=check))
