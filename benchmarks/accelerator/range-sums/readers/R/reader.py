"""Read a guaranteed valid integer range sum without importing a parser."""


def read(source, params):
    body, *clauses = source.split(" for ")
    leaves = params.copy()
    rows = []
    for index, clause in enumerate(clauses):
        name, stop = clause.split(" in ", 1)
        row = [0] * (index + 1)
        # Drop range( and the closing parentheses, including the outer sum.
        for term in stop.replace(" ", "")[6:].rstrip(")").split("+"):
            if term[0].isdigit():
                if "*" in term:
                    factor, variable = term.split("*")
                    row[leaves[variable][1] + 1] += int(factor)
                else:
                    row[0] += int(term)
            else:
                value = leaves[term]
                if type(value) is int:
                    row[0] += value
                else:
                    row[value[1] + 1] += 1
        rows.append(tuple(row))
        leaves[name.strip()] = ("var", index)

    # Only five punctuation marks can separate atoms. Keep identifiers intact.
    words = (body.partition("(")[2].replace("(", " ( ").replace(")", " ) ")
             .replace("+", " + ").replace("-", " - ").replace("*", " * "))
    tokens = iter(words.split())
    stack = []
    left = sign = product = None
    for token in tokens:
        # This position always expects an operand, so a minus is a literal sign.
        if token == "(":
            stack.append((left, sign, product))
            left = sign = product = None
            continue
        if token == "-":
            value = -int(next(tokens))
        elif token[0].isdigit():
            value = int(token)
        else:
            value = leaves[token]

        while True:
            if product is not None:
                value = ("*", product, value)
            op = next(tokens, None)
            if op == "*":
                product = value
                break
            if left is not None:
                value = (sign, left, value)
            if op is None:
                return tuple(rows), value
            if op == ")":
                # A finished group is one operand of the enclosing expression.
                left, sign, product = stack.pop()
                continue
            left, sign, product = value, op, None
            break
    raise ValueError("missing expression")
