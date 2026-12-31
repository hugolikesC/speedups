"""Read a valid affine assignment block without executing its source."""


def _expression(text, rows):
    tokens = text.split()
    if len(tokens) == 1:
        token = tokens[0]
        value = rows.get(token)
        return int(token) if value is None else value

    # subtotal contains finished terms. The product includes the sign
    # of the current term and any factors to the left of the next atom.
    subtotal = 0
    product = 1
    need_atom = True
    stack = []
    for token in tokens:
        if need_atom:
            if token == "-":
                product = -product
            elif token == "(":
                stack.append((subtotal, product))
                subtotal, product = 0, 1
            else:
                value = rows.get(token)
                product *= int(token) if value is None else value
                need_atom = False
        elif token == "*":
            need_atom = True
        elif token == ")":
            if not stack:
                raise ValueError("unmatched parenthesis")
            value = subtotal + product
            subtotal, product = stack.pop()
            product *= value
        elif token == "+" or token == "-":
            subtotal += product
            product = 1 if token == "+" else -1
            need_atom = True
        else:
            raise ValueError("expected arithmetic operator")
    if need_atom or stack:
        raise ValueError("incomplete expression")
    return subtotal + product


def parse(source, names):
    # Represent the constant at place zero and each input at a distinct
    # positive power of 2**21. Each multiplication has a scalar operand.
    rows = {name: 1 << (21 * i) for i, name in enumerate(names, 1)}
    bias = (1 + sum(rows.values())) << 20

    # Spaces around punctuation let split() isolate tokens. Commas can
    # only separate parallel targets or right-hand expressions.
    spaced = (source.replace("+", " + ").replace("-", " - ").replace("*", " * ")
              .replace("(", " ( ").replace(")", " ) "))
    for line in spaced.splitlines():
        left, _, right = line.partition("=")
        left = left.replace(" ", "")
        if "," in left:
            values = [_expression(part, rows) for part in right.split(",")]
            rows.update(zip(left.split(","), values))
        else:
            value = _expression(right, rows)
            op = left[-1]
            if op == "+":
                rows[left[:-1]] += value
            elif op == "-":
                rows[left[:-1]] -= value
            elif op == "*":
                rows[left[:-1]] *= value
            else:
                rows[left] = value

    # Add 2**20 to every signed digit before unpacking. Only the final
    # rows need to fit. The low digit (the offset) goes last in the result.
    shifts = (*range(21, 21 * (len(names) + 1), 21), 0)
    matrix = []
    for name in names:
        packed = rows[name] + bias
        matrix.append(tuple(((packed >> pos) & 0x1fffff) - 0x100000 for pos in shifts))
    return tuple(matrix)
