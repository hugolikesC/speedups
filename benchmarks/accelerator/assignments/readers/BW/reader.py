"""Translate a valid affine assignment block to an integer matrix."""


def _read(text, bindings):
    # Copies and literal assignments need no operator scan.
    atom = bindings.get(text)
    if atom is not None:
        return atom
    if text.isdecimal() or (text[0] == "-" and text[1:].isdecimal()):
        return int(text)

    # Each level keeps the completed additive terms and the signed
    # product still in progress. Only a literal can have a unary sign.
    parts = text.replace("+", " + ").replace("-", " - ").replace("*", " * ")
    tokens = iter(parts.replace("(", " ( ").replace(")", " ) ").split())
    stack = []
    subtotal = 0
    product = 1
    for token in tokens:
        if token == "(":
            stack.append((subtotal, product))
            subtotal = 0
            product = 1
            continue
        if token == "-":
            factor = -int(next(tokens))
        else:
            factor = bindings.get(token)
            if factor is None:
                factor = int(token)
        product *= factor
        op = next(tokens, None)
        while op == ")":
            group = subtotal + product
            subtotal, product = stack.pop()
            product *= group
            op = next(tokens, None)
        if op is None:
            if stack:
                raise ValueError("missing closing parenthesis")
            return subtotal + product
        if op != "*":
            subtotal += product
            if op == "+":
                product = 1
            elif op == "-":
                product = -1
            else:
                raise ValueError("unknown operator")
    raise ValueError("missing operand")


def parse(source, names):
    """Read the specified grammar, assuming its linearity and size bounds."""
    # The constant occupies place zero. Variable i starts as B**(i+1)
    # for B = 2**21. Products in the grammar always have a scalar side.
    width = len(names)
    shifts = range(21, 21 * (width + 1), 21)
    bindings = {name: 1 << shift for name, shift in zip(names, shifts)}

    for line in source.replace(" ", "").split("\n"):
        lhs, rhs = line.split("=")
        if "," in lhs:
            # Materialize all reads before replacing a single binding.
            values = [_read(part, bindings) for part in rhs.split(",")]
            bindings.update(zip(lhs.split(","), values))
        else:
            value = _read(rhs, bindings)
            op = lhs[-1]
            if op == "+":
                bindings[lhs[:-1]] += value
            elif op == "-":
                bindings[lhs[:-1]] -= value
            elif op == "*":
                bindings[lhs[:-1]] *= value
            else:
                bindings[lhs] = value

    # No truncation happens before the final decode. At that point each
    # coefficient plus the half-base fits in one unsigned base-B digit.
    half = 1 << 20
    mask = (1 << 21) - 1
    bias = ((1 << (21 * (width + 1))) - 1) // mask * half
    order = (*shifts, 0)
    result = []
    for name in names:
        word = bindings[name] + bias
        result.append(tuple([(word >> shift & mask) - half for shift in order]))
    return tuple(result)
