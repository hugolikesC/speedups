"""Read a guaranteed-valid integer range sum without evaluating it."""


def _expr(tokens, atoms):
    # Keep a completed sum and a pending product at each parenthesis depth.
    left = sign = product = None
    while True:
        token = next(tokens)
        if token == "(":
            value = _expr(tokens, atoms)
        elif token == "-":
            value = -int(next(tokens))
        elif token.isdigit():
            value = int(token)
        else:
            value = atoms[token]

        if product is not None:
            value = ("*", product, value)
        op = next(tokens, ")")
        if op == "*":
            product = value
            continue
        if left is not None:
            value = (sign, left, value)
        if op == ")":
            return value
        left, sign, product = value, op, None


def read(source, params):
    """Return ordered affine stop rows and the unchanged binary expression tree."""
    head, *loops = source.split(" for ")
    atoms = params.copy()
    bounds = []
    for i, clause in enumerate(loops):
        header, body = clause.split("(", 1)
        name = header.split()[0]
        stop = body.partition(")")[0].replace(" ", "")
        row = [0] * (i + 1)
        for term in stop.split("+"):
            if "*" in term:
                scale, key = term.split("*")
                row[atoms[key][1] + 1] += int(scale)
            else:
                leaf = atoms.get(term)
                if leaf is None:
                    row[0] += int(term)
                elif type(leaf) is int:
                    row[0] += leaf
                else:
                    row[leaf[1] + 1] += 1
        bounds.append(tuple(row))
        atoms[name] = ("var", i)

    # Split only on punctuation. Index and parameter names can contain
    # fragments of every keyword. The outer closing parenthesis is implicit.
    text = head.partition("(")[2]
    tokens = (text.replace("(", " ( ").replace(")", " ) ")
              .replace("*", " * ").replace("+", " + ").replace("-", " - ").split())
    return tuple(bounds), _expr(iter(tokens), atoms)
