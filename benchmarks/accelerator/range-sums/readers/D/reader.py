"""Read a guaranteed-valid integer range total without evaluating it."""


def _group(tokens, names):
    # Each iteration consumes one operand and the operator following it.
    # The pending product binds more tightly than the saved additive prefix.
    left = sign = product = None
    for token in tokens:
        if token == "(":
            value = _group(tokens, names)
        elif token == "-":
            value = -int(next(tokens))
        elif token.isdigit():
            value = int(token)
        else:
            value = names[token]

        if product is not None:
            value = ("*", product, value)
        op = next(tokens)
        if op == "*":
            product = value
            continue
        if left is not None:
            value = (sign, left, value)
        if op == ")":
            return value
        left, sign, product = value, op, None
    raise ValueError("missing closing parenthesis")


def read(source, params):
    """Return offset-first range rows and the unsimplified expression tree."""
    parts = iter(source.split(" for "))
    body = next(parts).partition("(")[2]
    names = params.copy()
    bounds = []
    for i, clause in enumerate(parts):
        name, spec = clause.split(" in ")
        # A stop has no inner parentheses. The last clause also closes sum.
        stop = spec.replace(" ", "")[6:].rstrip(")")
        row = [0] * (i + 1)
        for term in stop.split("+"):
            if "*" in term:
                factor, index = term.split("*")
                row[names[index][1] + 1] += int(factor)
            elif term.isdigit():
                row[0] += int(term)
            else:
                value = names[term]
                if type(value) is int:
                    row[0] += value
                else:
                    row[value[1] + 1] += 1
        bounds.append(tuple(row))
        names[name.strip()] = ("var", i)

    # Supply a closing token so all groups, including the root, end alike.
    body = body.replace("(", " ( ").replace(")", " ) ")
    body = body.replace("*", " * ").replace("+", " + ").replace("-", " - ")
    tokens = body.split()
    tokens.append(")")
    return tuple(bounds), _group(iter(tokens), names)
