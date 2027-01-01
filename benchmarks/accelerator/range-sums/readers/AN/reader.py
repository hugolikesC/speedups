"""Read a valid range total into affine stops and an ordered expression."""


def read(source, params):
    head, *clauses = source.split(" for ")
    symbols = params.copy()
    bounds = []
    for clause in clauses:
        header, _, body = clause.partition("(")
        name = header.split(None, 1)[0]
        stop = body.partition(")")[0].replace(" ", "")
        index = len(bounds)
        row = [0] * (index + 1)
        for term in stop.split("+"):
            if term[0] <= "9":
                if "*" in term:
                    factor, key = term.split("*")
                    row[symbols[key][1] + 1] += int(factor)
                else:
                    row[0] += int(term)
            else:
                field = symbols[term]
                if type(field) is int:
                    row[0] += field
                else:
                    row[field[1] + 1] += 1
        bounds.append(tuple(row))
        symbols[name] = ("var", index)

    text = head.partition("(")[2]
    words = iter(
        text.replace("(", " ( ").replace(")", " ) ")
        .replace("+", " + ").replace("-", " - ").replace("*", " * ").split()
    )
    frames = []
    left = op = product = None
    for word in words:
        # This position always starts an operand, including after '*'.
        if word == "(":
            frames.append((left, op, product))
            left = product = None
            continue
        if word == "-":
            value = -int(next(words))
        elif word[0] <= "9":
            value = int(word)
        else:
            value = symbols[word]

        while True:
            if product is not None:
                value = ("*", product, value)
            following = next(words, None)
            if following == "*":
                product = value
                break
            if left is not None:
                value = (op, left, value)
            if following is None:
                return tuple(bounds), value
            if following == ")":
                left, op, product = frames.pop()
                continue
            left, op, product = value, following, None
            break
    raise ValueError("incomplete expression")
