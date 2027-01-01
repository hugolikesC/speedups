"""Read the guaranteed-valid range-sum grammar without executing the input."""


def _expression(tokens, values):
    # Each iteration reads an operand and then the operator following it.
    # Only an explicit group needs another frame.
    left = sign = product = None
    for token in tokens:
        if token == "(":
            node = _expression(tokens, values)
        elif token == "-":
            node = -int(next(tokens))
        elif token.isdigit():
            node = int(token)
        else:
            node = values[token]

        if product is not None:
            node = ("*", product, node)
        op = next(tokens, ")")
        if op == "*":
            product = node
            continue
        if left is not None:
            node = (sign, left, node)
        if op == ")":
            return node
        left, sign, product = node, op, None
    raise ValueError("missing operand")


def read(source, params):
    """Return offset-first range rows and the original binary expression tree."""
    head, *loops = source.split(" for ")
    values = params.copy()
    bounds = []
    for index, clause in enumerate(loops):
        name, _, call = clause.partition(" in ")
        # Skip the six characters of "range(" and discard closing brackets.
        stop = call.replace(" ", "")[6:].rstrip(")")
        if index == 0 and "+" not in stop:
            # No earlier variable can occur in the outermost stop.
            constant = int(stop) if stop.isdigit() else values[stop]
            bounds.append((constant,))
        else:
            row = [0] * (index + 1)
            for term in stop.split("+"):
                if term.isdigit():
                    row[0] += int(term)
                elif "*" in term:
                    factor, var = term.split("*")
                    row[values[var][1] + 1] += int(factor)
                else:
                    leaf = values[term]
                    if type(leaf) is int:
                        row[0] += leaf
                    else:
                        row[leaf[1] + 1] += 1
            bounds.append(tuple(row))
        values[name.strip()] = ("var", index)

    text = head[head.index("(") + 1:]
    tokens = (
        text.replace("(", " ( ").replace(")", " ) ")
        .replace("+", " + ").replace("-", " - ").replace("*", " * ").split()
    )
    return tuple(bounds), _expression(iter(tokens), values)
