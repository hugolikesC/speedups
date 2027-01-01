"""Read guaranteed-valid range sums without executing them or loading a parser."""


def read(source, params):
    # Keywords have spaces on both sides, even in the most compact input.
    head, *clauses = source.split(" for ")
    symbols = params.copy()
    bounds = []
    for i, clause in enumerate(clauses):
        name, _, call = clause.split(None, 2)
        # No parentheses occur inside a stop. The last clause also closes sum.
        stop = call.replace(" ", "")[6:].rstrip(")")
        row = [0] * (i + 1)
        for term in stop.split("+"):
            value = symbols.get(term)
            if value is None:
                if "*" in term:
                    scale, index = term.split("*")
                    row[1 + symbols[index][1]] += int(scale)
                else:
                    row[0] += int(term)
            elif type(value) is int:
                row[0] += value
            else:
                row[1 + value[1]] += 1
        bounds.append(tuple(row))
        symbols[name] = ("var", i)

    body = head.partition("(")[2]
    tokens = iter(body.replace("(", " ( ").replace(")", " ) ")
                  .replace("*", " * ").replace("+", " + ").replace("-", " - ").split())
    groups = []
    left = sign = product = None
    while True:
        # Only a literal can follow a minus in operand position.
        token = next(tokens)
        if token == "(":
            groups.append((left, sign, product))
            left = product = None
            continue
        if token == "-":
            value = -int(next(tokens))
        elif token.isdigit():
            value = int(token)
        else:
            value = symbols[token]

        # Products close before sums. A closed group becomes one operand
        # of its parent, which may itself close immediately.
        while True:
            if product is not None:
                value = ("*", product, value)
            op = next(tokens, None)
            if op == "*":
                product = value
                break
            if left is not None:
                value = (sign, left, value)
            if op == ")":
                left, sign, product = groups.pop()
            elif op is None:
                return tuple(bounds), value
            else:
                left, sign, product = value, op, None
                break
