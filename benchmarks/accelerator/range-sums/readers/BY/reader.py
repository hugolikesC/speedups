"""Read a guaranteed-valid integer range sum without executing its text."""


def read(source, params):
    # Mark real clause boundaries before stripping spaces. Commas do not
    # occur in this grammar. After space removal the prefix is always sum(
    # and the final character closes that call.
    body = source.replace(" for ", ",").replace(" ", "")[4:-1]
    expression, *clauses = body.split(",")
    symbols = params.copy()
    lookup = symbols.get
    bounds = []
    for i, clause in enumerate(clauses):
        # The opening parenthesis anchors the suffix even for names that
        # contain "inrange". The other end is the range's closing parenthesis.
        name, stop = clause[:-1].split("inrange(")
        row = [0] * (i + 1)
        for term in stop.split("+"):
            entry = lookup(term)
            if type(entry) is int:
                row[0] += entry
            elif entry is not None:
                row[entry[1] + 1] += 1
            elif "*" in term:
                weight, index = term.split("*")
                row[symbols[index][1] + 1] += int(weight)
            else:
                row[0] += int(term)
        bounds.append(tuple(row))
        symbols[name] = ("var", i)

    # Keep a completed additive prefix and at most one pending product
    # per level. A missing value distinguishes a negative literal from
    # subtraction, even when a previous leaf was the integer zero.
    text = expression.replace("+", " + ").replace("-", " - ").replace("*", " * ")
    if "(" in text:
        text = text.replace("(", " ( ").replace(")", " ) ")
    words = iter(text.split())
    stack = []
    left = op = factor = value = None
    for word in words:
        if word == "(":
            stack.append((left, op, factor))
            left = op = factor = None
            continue
        if word == ")":
            if op is not None:
                value = (op, left, value)
            left, op, factor = stack.pop()
        elif value is not None:
            if word == "*":
                factor = value
            else:
                left = value if op is None else (op, left, value)
                op = word
            value = None
            continue
        elif word == "-":
            value = -int(next(words))
        else:
            value = lookup(word)
            if value is None:
                value = int(word)
        if factor is not None:
            value = ("*", factor, value)
            factor = None

    if op is not None:
        value = (op, left, value)
    return tuple(bounds), value
