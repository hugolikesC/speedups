"""Read a guaranteed-valid range total without importing a parser."""


def read(source, params):
    # Mark keywords before removing spaces. A bar cannot occur in this grammar.
    compact = source.replace(" for ", "|").replace(" in ", "|").replace(" ", "")
    parts = compact[4:-1].split("|")

    # Each binding gives the bound column, its increment and the expression leaf.
    indices = ((1, 1, ("var", 0)), (2, 1, ("var", 1)), (3, 1, ("var", 2)),
               (4, 1, ("var", 3)), (5, 1, ("var", 4)))
    symbols = {"0": (0, 0, 0), "1": (0, 1, 1), "2": (0, 2, 2)}
    for name, number in params.items():
        symbols[name] = (0, number, number)
    lookup = symbols.get
    bounds = []
    for pos in range(1, len(parts), 2):
        slot = pos // 2
        row = [0] * (slot + 1)
        for term in parts[pos + 1][6:-1].split("+"):
            entry = lookup(term)
            if entry is not None:
                row[entry[0]] += entry[1]
            elif "*" in term:
                scale, name = term.split("*")
                row[symbols[name][0]] += int(scale)
            else:
                row[0] += int(term)
        bounds.append(tuple(row))
        symbols[parts[pos]] = indices[slot]

    text = parts[0]
    single = lookup(text.strip("()"))
    if single is not None:
        return tuple(bounds), single[2]

    # The extra closing parenthesis flushes the outermost expression.
    tokens = iter((text + ")").replace("(", "( ").replace(")", " )")
                  .replace("+", " + ").replace("-", " - ").replace("*", " * ").split())
    stack = ["("]
    value = None
    for token in tokens:
        if value is None:
            if token == "(":
                stack.append("(")
            elif token == "-":
                value = -int(next(tokens))
            else:
                entry = lookup(token)
                value = int(token) if entry is None else entry[2]
            continue

        # Only an incoming multiplication may defer a pending sum or difference.
        while stack[-1] != "(" and (token != "*" or stack[-1] == "*"):
            value = (stack.pop(), stack.pop(), value)
        if token == ")":
            stack.pop()
        else:
            stack.append(value)
            stack.append(token)
            value = None
    return tuple(bounds), value
