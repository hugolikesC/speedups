"""Read the guaranteed range-sum grammar without importing a parser."""


def _tree(expr, symbols):
    tokens = iter(expr.replace("(", " ( ").replace(")", " ) ")
                  .replace("+", " + ").replace("-", " - ").replace("*", " * ").split())
    groups = []
    left = sign = product = None
    for word in tokens:
        # Each pass starts where an operand is required.
        if word == "(":
            groups.append((left, sign, product))
            left = sign = product = None
            continue
        if word == "-":
            node = -int(next(tokens))
        else:
            node = symbols.get(word)
            if node is None:
                node = int(word)

        # Closing a group gives another operand in the enclosing group.
        while True:
            if product is not None:
                node = ("*", product, node)
            op = next(tokens, None)
            if op == "*":
                product = node
                break
            if left is not None:
                node = (sign, left, node)
            if op is None:
                return node
            if op == ")":
                left, sign, product = groups.pop()
            else:
                left, sign, product = node, op, None
                break
    raise ValueError("incomplete arithmetic expression")


def read(source, params):
    """Return the bound rows and intact expression tree for one valid sum."""
    # Neither separator can appear in a valid input. Mark the keywords
    # before removing the spaces that distinguish them from name fragments.
    compact = source.replace(" for ", "|").replace(" in ", "=").replace(" ", "")
    expr, *clauses = compact[4:-1].split("|")
    symbols = params.copy()
    bounds = []
    for i, clause in enumerate(clauses):
        name, stop = clause.split("=range(")
        row = [0] * (i + 1)
        for term in stop[:-1].split("+"):
            value = symbols.get(term)
            if type(value) is int:
                row[0] += value
            elif value is not None:
                row[value[1] + 1] += 1
            elif "*" in term:
                scale, key = term.split("*")
                row[symbols[key][1] + 1] += int(scale)
            else:
                row[0] += int(term)
        bounds.append(tuple(row))
        symbols[name] = ("var", i)
    return tuple(bounds), _tree(expr, symbols)
