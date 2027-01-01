"""Read a valid integer range sum without evaluating its expression."""


def read(source, params):
    head, *clauses = source.split(" for ")
    names = params.copy()
    bounds = []
    for clause in clauses:
        name, _, call = clause.split(None, 2)
        stop = call[call.index("(") + 1:call.index(")")].replace(" ", "")
        row = [0] * (len(bounds) + 1)
        for term in stop.split("+"):
            if "*" in term:
                factor, index = term.split("*")
                row[1 + names[index][1]] += int(factor)
            else:
                value = names.get(term)
                if value is None:
                    row[0] += int(term)
                elif type(value) is int:
                    row[0] += value
                else:
                    row[1 + value[1]] += 1
        names[name] = ("var", len(bounds))
        bounds.append(tuple(row))

    text = head.partition("(")[2].strip()
    if text in names:
        return tuple(bounds), names[text]
    return tuple(bounds), _expression(text, names)


def _expression(text, names):
    # Space out only punctuation. A '-' in operand position always
    # introduces a literal, so no special token form is necessary.
    tokens = iter(text.replace("(", " ( ").replace(")", " ) ")
                  .replace("+", " + ").replace("-", " - ").replace("*", " * ").split())
    frames = []
    left = op = product = None
    for word in tokens:
        if word == "(":
            frames.append((left, op, product))
            left = op = product = None
            continue
        value = names.get(word)
        if value is None:
            value = -int(next(tokens)) if word == "-" else int(word)

        # A closed group is itself an operand of the enclosing expression.
        while True:
            if product is not None:
                value = ("*", product, value)
            following = next(tokens, None)
            if following == "*":
                product = value
                break
            if left is not None:
                value = (op, left, value)
            if following == ")":
                left, op, product = frames.pop()
                continue
            if following is None:
                return value
            left, op, product = value, following, None
            break
    raise ValueError("incomplete expression")
