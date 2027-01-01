"""Read the guaranteed range-sum grammar without running the expression."""


def _expression(text, values):
    # Each iteration starts at a factor. Reading the following operator
    # separately distinguishes binary subtraction from a negative literal.
    words = iter(
        text.replace("(", " ( ").replace(")", " ) ")
        .replace("+", " + ").replace("-", " - ").replace("*", " * ").split()
    )
    stack = []
    left = product = sign = None
    for word in words:
        if word == "(":
            stack.append((left, sign, product))
            left = product = sign = None
            continue
        if word == "-":
            value = -int(next(words))
        else:
            value = values.get(word)
            if value is None:
                value = int(word)

        while True:
            if product is not None:
                value = ("*", product, value)
            op = next(words, None)
            if op == "*":
                product = value
                break
            if left is not None:
                value = (sign, left, value)
            if op is None:
                return value
            if op == ")":
                left, sign, product = stack.pop()
                continue
            left, sign, product = value, op, None
            break
    raise ValueError("missing factor")


def read(source, params):
    """Return affine stop rows and the unsimplified expression tree."""
    # These separators have mandatory spaces on both sides. Extra spaces
    # survive at field edges, and keyword fragments in names stay intact.
    parts = iter(source.partition("(")[2].split(" for "))
    expression = next(parts)
    values = params.copy()
    bounds = []
    for i, clause in enumerate(parts):
        name, _, call = clause.partition(" in ")
        stop = call.partition("(")[2].rstrip(" )").replace(" ", "")
        row = [0] * (i + 1)
        for term in stop.split("+"):
            item = values.get(term)
            if type(item) is int:
                row[0] += item
            elif item is not None:
                row[item[1] + 1] += 1
            elif "*" in term:
                scale, variable = term.split("*")
                row[values[variable][1] + 1] += int(scale)
            else:
                row[0] += int(term)
        bounds.append(tuple(row))
        values[name.strip()] = ("var", i)
    return tuple(bounds), _expression(expression, values)
