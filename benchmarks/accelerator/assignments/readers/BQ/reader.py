"""Read valid affine assignments into rows packed in signed Python integers."""

from struct import Struct


def _expression(text, rows):
    tokens = text.split()
    if len(tokens) == 1:
        value = rows.get(tokens[0])
        return int(tokens[0]) if value is None else value

    # A sum of completed terms and one signed product in progress.
    total = 0
    term = 1
    need_atom = True
    stack = []
    for token in tokens:
        if need_atom:
            if token == "-":
                term = -term
            elif token == "(":
                stack.append((total, term))
                total, term = 0, 1
            else:
                value = rows.get(token)
                term *= int(token) if value is None else value
                need_atom = False
        elif token == ")" and stack:
            inner = total + term
            total, term = stack.pop()
            term *= inner
        else:
            if token == "+":
                total += term
                term = 1
            elif token == "-":
                total += term
                term = -1
            elif token != "*":
                raise ValueError("expected an arithmetic operator")
            need_atom = True
    if stack or need_atom:
        raise ValueError("incomplete expression")
    return total + term


def parse(source, names):
    """Return coefficients in names order followed by each row's offset."""
    d = len(names)
    # Use base 2**40 with the constant in the least significant digit.
    rows = {name: 1 << (40 * (d - i)) for i, name in enumerate(names)}
    body = (source.replace("+", " + ").replace("-", " - ").replace("*", " * ")
            .replace("(", " ( ").replace(")", " ) "))
    for line in body.splitlines():
        left, _, right = line.partition("=")
        if "," in left:
            targets = left.replace(",", " ").split()
            values = [_expression(item, rows) for item in right.split(",")]
            rows.update(zip(targets, values, strict=True))
            continue
        parts = left.split()
        name = parts[0]
        value = _expression(right, rows)
        if len(parts) == 1:
            rows[name] = value
        elif parts[1] == "+":
            rows[name] += value
        elif parts[1] == "-":
            rows[name] -= value
        elif parts[1] == "*":
            rows[name] *= value
        else:
            raise ValueError("unsupported assignment")

    # Add 2**32 to each final coefficient to absorb its sign in a spare
    # byte. Read the remaining four bytes as a signed big-endian integer.
    bias = int.from_bytes(b"\x01\x00\x00\x00\x00" * (d + 1), "big")
    unpack = Struct(">" + "xi" * (d + 1)).unpack
    size = 5 * (d + 1)
    return tuple(unpack((row + bias).to_bytes(size, "big")) for row in rows.values())
