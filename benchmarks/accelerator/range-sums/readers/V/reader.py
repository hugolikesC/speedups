"""Read guaranteed range sums without loading a general Python parser."""


def _expression(tokens, lookup):
    # At each nesting level keep a completed sum and the pending product.
    prefix = sign = product = None
    for token in tokens:
        if token == "(":
            value = _expression(tokens, lookup)
        elif token == "-":
            # At an operand position a minus can only start a literal.
            value = -int(next(tokens))
        else:
            value = lookup(token)
            if value is None:
                value = int(token)

        if product is not None:
            value = ("*", product, value)
        op = next(tokens, None)
        if op == "*":
            product = value
            continue
        if sign is not None:
            value = (sign, prefix, value)
        if op is None or op == ")":
            return value
        prefix, sign, product = value, op, None
    raise ValueError("missing operand")


def read(source, params):
    """Return affine stop rows and the unsimplified expression tree."""
    expr, *clauses = source.partition("(")[2].split(" for ")
    scope = params.copy()
    lookup = scope.get
    bounds = []
    for index, clause in enumerate(clauses):
        name, _, call = clause.split(None, 2)
        # The first closing parenthesis always ends this ungrouped stop.
        stop = call[call.index("(") + 1:call.index(")")].replace(" ", "")
        row = [0] * (index + 1)
        for term in stop.split("+"):
            if "*" in term:
                coefficient, variable = term.split("*")
                row[scope[variable][1] + 1] += int(coefficient)
            else:
                item = lookup(term)
                if item is None:
                    row[0] += int(term)
                elif type(item) is int:
                    row[0] += item
                else:
                    row[item[1] + 1] += 1
        bounds.append(tuple(row))
        scope[name] = ("var", index)

    words = (expr.replace("(", " ( ").replace(")", " ) ")
             .replace("+", " + ").replace("-", " - ").replace("*", " * ").split())
    return tuple(bounds), _expression(iter(words), lookup)
