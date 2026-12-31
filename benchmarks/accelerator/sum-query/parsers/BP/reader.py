"""One-shot reader for the promised ASCII sum comprehension grammar."""


def _index(tokens, i):
    if tokens[i] != "[" or tokens[i + 2] != "]":
        raise ValueError("expected a field subscript")
    digit = tokens[i + 1]
    if digit not in ("0", "1", "2", "3"):
        raise ValueError("invalid field index")
    return ord(digit) - 48


def _formula(tokens, i):
    # Each call handles one parenthesis level. Finish a product before
    # attaching it to the preceding sum, folding both from the left.
    pending = product = None
    while True:
        token = tokens[i]
        negative = token == "-"
        if negative:
            i += 1
            token = tokens[i]
        if token == "(":
            part, i = _formula(tokens, i + 1)
            if tokens[i] != ")":
                raise ValueError("unclosed arithmetic group")
            i += 1
        elif token.isdecimal():
            part = int(token)
            i += 1
        else:
            part = token, _index(tokens, i + 1)
            i += 4
        if negative:
            if type(part) is not int:
                raise ValueError("minus requires an integer literal")
            part = -part
        product = part if product is None else ("*", product, part)
        op = tokens[i]
        if op != "*":
            if pending is not None:
                product = pending, left, product
            if op != "+" and op != "-":
                return product, i
            left, pending, product = product, op, None
        i += 1


def _bind(node, positions):
    if type(node) is int:
        return node
    if len(node) == 2:
        return "col", positions[node[0]], node[1]
    op, left, right = node
    return op, _bind(left, positions), _bind(right, positions)


def _edge(tokens, i, positions, child):
    x = positions[tokens[i]]
    a = _index(tokens, i + 1)
    i += 4
    # The left closing bracket separates the comparison. The right
    # identifier may share its token with the operator, as in a[0]<=b[1].
    combined = tokens[i]
    width = 2 if combined[1:2] == "=" else 1
    op = combined[:width]
    if op not in ("<", "<=", ">", ">=", "==", "!="):
        raise ValueError("invalid comparison")
    name = combined[width:]
    if not name:
        i += 1
        name = tokens[i]
    y = positions[name]
    b = _index(tokens, i + 1)
    if x == child and y < child:
        x, a, b = y, b, a
        if op[0] == "<":
            op = ">" + op[1:]
        elif op[0] == ">":
            op = "<" + op[1:]
    elif y != child or x >= child:
        raise ValueError("comparison must connect this row to an earlier row")
    return (x, a, op, b), i + 4


def parse(source):
    """Return table names, parent-first comparisons and the binary formula."""
    tokens = (source.replace("(", " ( ").replace(")", " ) ")
              .replace("[", " [ ").replace("]", " ] ")
              .replace("+", " + ").replace("-", " - ").replace("*", " * ").split())
    if len(tokens) < 8 or tokens[0] != "sum" or tokens[1] != "(" or tokens[-1] != ")":
        raise ValueError("expected a sum comprehension")
    try:
        formula, i = _formula(tokens, 2)
        names, edges, positions = [], [], {}
        while tokens[i] == "for":
            child = len(names)
            if tokens[i + 2] != "in":
                raise ValueError("expected a table binding")
            positions[tokens[i + 1]] = child
            names.append(tokens[i + 3])
            i += 4
            if tokens[i] == "if":
                edge, i = _edge(tokens, i + 1, positions, child)
                edges.append(edge)
            elif child:
                edges.append((0, 0, "*", 0))
        if not names or i != len(tokens) - 1:
            raise ValueError("invalid clause sequence")
        return tuple(names), tuple(edges), _bind(formula, positions)
    except (KeyError, IndexError) as error:
        raise ValueError("unknown row or incomplete expression") from error
