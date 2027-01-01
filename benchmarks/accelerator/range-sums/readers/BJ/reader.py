"""Read a guaranteed-valid integer range sum without importing a parser."""


def _tree(text, symbols):
    # Each pass uses a string operation over at most 800 characters.
    parts = iter(text.replace("(", " ( ").replace(")", " ) ")
                 .replace("+", " + ").replace("-", " - ").replace("*", " * ").split())
    frames = []
    left = op = product = None
    for token in parts:
        # At this position a minus can only belong to a literal.
        if token == "(":
            frames.append((left, op, product))
            left = op = product = None
            continue
        if token == "-":
            value = -int(next(parts))
        else:
            value = symbols.get(token)
            if value is None:
                value = int(token)

        # Finish products before folding the preceding sum or difference.
        # A completed group becomes one operand in its enclosing frame.
        while True:
            if product is not None:
                value = ("*", product, value)
            separator = next(parts, None)
            if separator == "*":
                product = value
                break
            if op is not None:
                value = (op, left, value)
            if separator is None:
                return value
            if separator == ")":
                left, op, product = frames.pop()
                continue
            left, op, product = value, separator, None
            break
    raise ValueError("missing operand")


def read(source, params):
    """Return the bound rows and unsimplified expression in loop order."""
    expression, *clauses = source.partition("(")[2].split(" for ")
    symbols = params.copy()
    lookup = symbols.get
    bounds = []
    for i, clause in enumerate(clauses):
        header, _, argument = clause.partition("(")
        stop = argument.partition(")")[0].replace(" ", "")
        if "+" not in stop and "*" not in stop:
            atom = lookup(stop)
            if type(atom) is tuple:
                row = [0] * (i + 1)
                row[1 + atom[1]] = 1
                bounds.append(tuple(row))
            else:
                offset = int(stop) if atom is None else atom
                bounds.append((offset,) + (0,) * i)
        else:
            row = [0] * (i + 1)
            for term in stop.split("+"):
                if "*" in term:
                    scale, name = term.split("*")
                    row[1 + symbols[name][1]] += int(scale)
                else:
                    atom = lookup(term)
                    if atom is None:
                        row[0] += int(term)
                    elif type(atom) is int:
                        row[0] += atom
                    else:
                        row[1 + atom[1]] += 1
            bounds.append(tuple(row))
        symbols[header.split(None, 1)[0]] = ("var", i)

    # Outer spaces and parentheses cannot hide a binary operator. Only
    # use the stripped text for leaf recognition, never to parse a tree.
    text = expression.strip(" ()")
    expr = lookup(text)
    if expr is None:
        if text.isdigit() or (text.startswith("-") and text[1:].isdigit()):
            expr = int(text)
        else:
            expr = _tree(expression, symbols)
    return tuple(bounds), expr
