"""Read a guaranteed-valid integer sum comprehension without executing it."""


def read(source, params):
    head, *clauses = source.split(" for ")
    names = params.copy()
    bounds = []
    for index, clause in enumerate(clauses):
        target, call = clause.split(" in ")
        # Stops have no grouping. Removing spaces leaves range(STOP)
        # with one additional closing parenthesis on the last clause.
        stop = call.replace(" ", "")[6:].rstrip(")")
        row = [0] * (index + 1)
        for term in stop.split("+"):
            if "*" in term:
                factor, name = term.split("*")
                row[names[name][1] + 1] += int(factor)
            elif term[0] <= "9":
                row[0] += int(term)
            else:
                value = names[term]
                if type(value) is int:
                    row[0] += value
                else:
                    row[value[1] + 1] += 1
        bounds.append(tuple(row))
        names[target.strip()] = ("var", index)

    # Close the outer expression with the same operation that closes a group.
    text = head.partition("(")[2] + ")"
    tokens = iter(text.replace("(", " ( ").replace(")", " ) ")
                  .replace("*", " * ").replace("+", " + ").replace("-", " - ").split())
    stack = []
    left = sign = product = None
    for word in tokens:
        if word == "(":
            stack.append((left, sign, product))
            left = sign = product = None
            continue
        if word == "-":
            value = -int(next(tokens))
        elif word[0] <= "9":
            value = int(word)
        else:
            value = names[word]

        while True:
            if product is not None:
                value = ("*", product, value)
            op = next(tokens)
            if op == "*":
                product = value
                break
            if sign is not None:
                value = (sign, left, value)
            if op != ")":
                left, sign, product = value, op, None
                break
            if not stack:
                return tuple(bounds), value
            left, sign, product = stack.pop()
    raise ValueError("missing expression")
