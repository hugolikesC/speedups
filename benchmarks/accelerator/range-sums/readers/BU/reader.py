"""Read a guaranteed-valid sum over nested integer ranges."""


def _group(words, leaves):
    # Each iteration starts at a factor and consumes its following operator.
    # Nested groups consume their own closing parenthesis on the same iterator.
    left = sign = product = None
    for word in words:
        if word == "(":
            term = _group(words, leaves)
        elif word == "-":
            term = -int(next(words))
        elif word.isdigit():
            term = int(word)
        else:
            term = leaves[word]

        if product is not None:
            term = ("*", product, term)
        following = next(words, ")")
        if following == "*":
            product = term
            continue
        if left is not None:
            term = (sign, left, term)
        if following == ")":
            return term
        left, sign, product = term, following, None
    raise ValueError("missing factor")


def read(source, params):
    """Return the affine bounds and unchanged arithmetic tree in loop order."""
    head, *loops = source.split(" for ")
    leaves = params.copy()
    bounds = []
    for i, clause in enumerate(loops):
        # Only the delimiter can end in '(', even for names ending in 'inrange'.
        name, stop = clause.replace(" ", "").split("inrange(")
        row = [0] * (i + 1)
        for part in stop.rstrip(")").split("+"):
            if part in params:
                row[0] += params[part]
            elif "*" in part:
                scale, index = part.split("*")
                row[leaves[index][1] + 1] += int(scale)
            elif part[0].isalpha():
                row[leaves[part][1] + 1] += 1
            else:
                row[0] += int(part)
        bounds.append(tuple(row))
        leaves[name] = ("var", i)

    expr = head[head.index("(") + 1:].strip()
    leaf = leaves.get(expr)
    if leaf is not None:
        return tuple(bounds), leaf
    words = (expr.replace("+", " + ").replace("-", " - ").replace("*", " * ")
             .replace("(", " ( ").replace(")", " ) ").split())
    return tuple(bounds), _group(iter(words), leaves)
