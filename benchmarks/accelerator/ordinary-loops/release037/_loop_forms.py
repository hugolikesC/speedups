"""Translate generator sums and independent fixed-step counters to reductions."""
from ._loop_plan import ast, _literal, _require


def generator(plan, statement):
    # Only the outermost expression can call sum. The generator's local
    # targets are bound in the order Python assigns them.
    _require(isinstance(statement, ast.Return))
    call = statement.value
    _require(isinstance(call, ast.Call) and not call.keywords and len(call.args) == 1)
    _require(isinstance(call.func, ast.Name) and call.func.id == "sum")
    _require("sum" not in plan.code.co_varnames)
    expr = call.args[0]
    _require(isinstance(expr, ast.GeneratorExp) and 1 <= len(expr.generators) <= 2)
    _require(set(plan.code.co_cellvars).issubset(plan.names))
    plan.uses_sum = True
    plan.target = None
    plan.initial = 0
    for i, part in enumerate(expr.generators):
        _require(not part.is_async and isinstance(part.target, ast.Name))
        _require(part.target.id not in ("range", "sum"))
        # A target inside a comprehension is local even when an outer
        # argument has that name. A later range must not read it as a parameter.
        _require(not part.ifs or i == len(expr.generators) - 1)
        loop = ast.For(target=part.target, iter=part.iter, body=[], orelse=[])
        plan._axis(loop, "xy"[i])
    ranges = " for x in range(n)"
    if len(plan.bounds) == 2:
        ranges += " for y in range(h)"
    filters = expr.generators[-1].ifs
    _require(len(filters) <= 1)
    item = expr.elt
    suffix = ""
    if isinstance(item, ast.IfExp):
        _require(len(plan.bounds) == 1 and not filters)
        test = plan._condition(item.test)
        yes, no = plan._expr(item.body), plan._expr(item.orelse)
        charge = f"({yes} if {test} else {no})"
    else:
        charge = plan._expr(item)
        if filters:
            suffix = " if " + plan._condition(filters[0])
    return "sum(" + charge + ranges + suffix + ")"


def running(plan, body):
    # A counter may advance before or after the charge. Represent its value
    # by its initial value plus the step times the number of updates so far.
    _require(len(body) in (4, 5))
    *assignments, loop, end = body
    _require(isinstance(end, ast.Return) and isinstance(end.value, ast.Name))
    _require(isinstance(loop, ast.For) and isinstance(loop.target, ast.Name))
    plan.target = end.value.id
    counter = {}
    initial = None
    for stmt in assignments:
        name = plan._assignment(stmt)
        _require(name not in plan.environment and name != loop.target.id)
        if name == plan.target:
            _require(initial is None)
            initial = _literal(stmt.value)
        else:
            _require(name not in counter)
            plan._bound(stmt.value)
            counter[name] = plan._expr(stmt.value)
    _require(initial is not None and len(counter) in (1, 2))
    plan.initial = initial
    plan.ordered = True
    steps = {}
    statements = plan._axis(loop, "x")
    for stmt in statements:
        if isinstance(stmt, ast.AugAssign) and isinstance(stmt.target, ast.Name):
            name = stmt.target.id
            if name in counter:
                _require(name not in steps and isinstance(stmt.op, (ast.Add, ast.Sub)))
                plan._bound(stmt.value)
                step = plan._expr(stmt.value)
                steps[name] = ("-" if isinstance(stmt.op, ast.Sub) else "+", step)
    _require(steps.keys() == counter.keys())

    def value(name, index):
        sign, step = steps[name]
        return f"({counter[name]}{sign}({step}*{index}))"

    for name in counter:
        plan.environment[name] = value(name, "x")
    plain = []
    conditional = None
    for stmt in statements:
        if isinstance(stmt, ast.If):
            _require(conditional is None and len(stmt.body) == 1 and len(stmt.orelse) <= 1)
            test = plan._condition(stmt.test)
            yes = plan._update(stmt.body[0])
            no = plan._update(stmt.orelse[0]) if stmt.orelse else "0"
            conditional = test, yes, no
        elif isinstance(stmt, ast.AugAssign) and isinstance(stmt.target, ast.Name) and stmt.target.id in counter:
            name = stmt.target.id
            plan.environment[name] = value(name, "(x+1)")
        else:
            plain.append(plan._update(stmt))
            _require(len(plain) <= 4)
    _require(plain or conditional is not None)
    charge = "+".join(plain)
    if conditional is not None:
        test, yes, no = conditional
        if plain:
            yes = f"({charge}+{yes})"
            no = f"({charge}+{no})"
        charge = f"({yes} if {test} else {no})"
    return "sum(" + charge + " for x in range(n))"
