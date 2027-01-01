"""Read guaranteed-valid range sums without loading a general parser."""


def _tree(text, symbols):
    if text.isidentifier():
        return symbols[text]
    if text.isdecimal():
        return int(text)

    # Between factors, + and - close a product. A minus in the factor
    # position always introduces a signed decimal literal.
    tokens = iter(text.replace("(", "( ").replace(")", " )")
                  .replace("+", " + ").replace("-", " - ").replace("*", " * ").split())
    groups = []
    left = sign = product = None
    for token in tokens:
        if token == "(":
            groups.append((left, sign, product))
            left = sign = product = None
            continue
        if token == "-":
            value = -int(next(tokens))
        elif token[0].isalpha():
            value = symbols[token]
        else:
            value = int(token)

        while True:
            if product is not None:
                value = ("*", product, value)
            op = next(tokens, None)
            if op == "*":
                product = value
                break
            if sign:
                value = (sign, left, value)
            if op is None:
                return value
            if op != ")":
                left, sign, product = value, op, None
                break
            # A finished group is a single factor of its enclosing product.
            left, sign, product = groups.pop()
    raise ValueError("Incomplete expression")


def read(source, params):
    clauses = iter(source.split(" for "))
    text = next(clauses).partition("(")[2].strip()
    symbols = params.copy()
    bounds = []
    for index, clause in enumerate(clauses):
        header, _, tail = clause.partition("(")
        name = header.split(None, 1)[0]
        stop = tail.partition(")")[0].replace(" ", "")
        # A single outer term can only be a decimal or a parameter.
        if index == 0 and "+" not in stop:
            bounds.append((symbols[stop] if stop[0].isalpha() else int(stop),))
            symbols[name] = ("var", 0)
            continue
        row = [0] * (index + 1)
        for term in stop.split("+"):
            if term[0].isalpha():
                ref = symbols[term]
                if type(ref) is int:
                    row[0] += ref
                else:
                    row[ref[1] + 1] += 1
            elif "*" in term:
                factor, key = term.split("*")
                row[symbols[key][1] + 1] += int(factor)
            else:
                row[0] += int(term)
        symbols[name] = ("var", index)
        bounds.append(tuple(row))
    return tuple(bounds), _tree(text, symbols)
