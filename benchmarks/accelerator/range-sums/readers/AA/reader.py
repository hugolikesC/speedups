"""Read valid one-line sums without evaluating the input."""


def read(source, params):
    # Mark the two mandatory word boundaries before deleting optional spaces.
    compact = source.replace(" for ", ":").replace(" in ", ":").replace(" ", "")
    fields = iter(compact[4:-1].split(":"))
    formula = next(fields)
    names = params.copy()
    bounds = []
    for index, name in enumerate(fields):
        row = [0] * (index + 1)
        for term in next(fields)[6:-1].split("+"):
            if term[0].isalpha():
                item = names[term]
                if type(item) is int:
                    row[0] += item
                else:
                    row[1 + item[1]] += 1
            elif "*" in term:
                scale, variable = term.split("*")
                row[1 + names[variable][1]] += int(scale)
            else:
                row[0] += int(term)
        bounds.append(tuple(row))
        names[name] = ("var", index)

    tokens = iter(
        formula.replace("(", " ( ").replace(")", " ) ")
        .replace("+", " + ").replace("-", " - ").replace("*", " * ").split()
    )
    stack = []
    subtotal = sign = product = None
    for token in tokens:
        # At the start of an operand a minus always introduces a literal.
        if token == "(":
            stack.append((subtotal, sign, product))
            subtotal = product = None
            continue
        if token == "-":
            value = -int(next(tokens))
        elif token.isdigit():
            value = int(token)
        else:
            value = names[token]

        # A completed group acts as a single operand at its enclosing level.
        while True:
            if product is not None:
                value = ("*", product, value)
            op = next(tokens, None)
            if op == "*":
                product = value
                break
            if subtotal is not None:
                value = (sign, subtotal, value)
            if op is None:
                return tuple(bounds), value
            if op != ")":
                subtotal, sign, product = value, op, None
                break
            subtotal, sign, product = stack.pop()
