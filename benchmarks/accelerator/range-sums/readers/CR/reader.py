"""Read the specified valid range sums without importing a parser."""


def _expression(text, symbols):
    leaf = symbols.get(text)
    if leaf is not None:
        return leaf

    words = iter(text.replace("(", " ( ").replace(")", " ) ")
                 .replace("+", " + ").replace("-", " - ").replace("*", " * ").split())
    stack = []
    left = join = product = None
    for word in words:
        # Operators are consumed below, so a minus here starts a literal.
        if word == "(":
            stack.append((left, join, product))
            left = join = product = None
            continue
        if word == "-":
            node = -int(next(words))
        else:
            node = symbols.get(word)
            if node is None:
                node = int(word)

        while True:
            if product is not None:
                node = ("*", product, node)
            op = next(words, None)
            if op == "*":
                product = node
                break
            if join is not None:
                node = (join, left, node)
            if op is None:
                return node
            if op == ")":
                # Treat a finished group as one operand of its outer product.
                left, join, product = stack.pop()
                continue
            left, join, product = node, op, None
            break
    raise ValueError("missing operand")


def read(source, params):
    """Return the affine stops and the unsimplified expression tree."""
    head, *clauses = source.split(" for ")
    symbols = params.copy()
    bounds = []
    for i, clause in enumerate(clauses):
        name, _, call = clause.split(None, 2)
        stop = call.partition("(")[2].partition(")")[0].replace(" ", "")
        if stop in params:
            bounds.append((params[stop],) + (0,) * i)
        else:
            row = [0] * (i + 1)
            for term in stop.split("+"):
                value = symbols.get(term)
                if type(value) is int:
                    row[0] += value
                elif value is not None:
                    row[1 + value[1]] += 1
                elif "*" in term:
                    scale, index = term.split("*")
                    row[1 + symbols[index][1]] += int(scale)
                else:
                    row[0] += int(term)
            bounds.append(tuple(row))
        symbols[name] = ("var", i)
    return tuple(bounds), _expression(head.partition("(")[2].strip(), symbols)
