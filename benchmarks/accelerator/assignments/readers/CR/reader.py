"""Read a valid affine assignment block without executing its text."""

from struct import Struct


def _value(text, rows):
    # Single names are common in parallel assignments.
    if " " not in text:
        return int(text) if text.isdigit() else rows[text]

    # Each parenthesis level has completed terms and one signed product.
    stack = []
    total = 0
    product = 1
    need_atom = True
    for token in text.split():
        if need_atom:
            if token == "(":
                stack.append((total, product))
                total, product = 0, 1
                continue
            if token == "-":
                product = -product
                continue
            product *= int(token) if token.isdigit() else rows[token]
            need_atom = False
        elif token == ")":
            inner = total + product
            total, product = stack.pop()
            product *= inner
        elif token == "*":
            need_atom = True
        elif token == "+" or token == "-":
            total += product
            product = 1 if token == "+" else -1
            need_atom = True
        else:
            raise ValueError("expected an operator")
    if need_atom or stack:
        raise ValueError("incomplete expression")
    return total + product


def parse(source, names):
    """Return one tuple of coefficients and an offset per output name."""
    d = len(names)
    # Substitute B**d, ..., B for the inputs. The offset has weight one.
    rows = {name: 1 << (32 * (d - i)) for i, name in enumerate(names)}

    # On valid input whitespace never separates two adjacent operands.
    text = source.replace(" ", "")
    for op in "+-*()":
        text = text.replace(op, " " + op + " ")
    for line in text.split("\n"):
        left, right = line.split("=")
        if " " in left:  # Only an augmented target contains an operator.
            name, op = left.split()
            value = _value(right, rows)
            if op == "+":
                rows[name] += value
            elif op == "-":
                rows[name] -= value
            else:
                rows[name] *= value
        elif "," in left:
            # Materialize every right side before changing any binding.
            values = [_value(expr, rows) for expr in right.split(",")]
            rows.update(zip(left.split(","), values))
        else:
            rows[left] = _value(right, rows)

    # Bias every signed digit into [0, B). Flip its high bit for signed unpack.
    width = d + 1
    bias = int.from_bytes(b"\x80\x00\x00\x00" * width, "big")
    unpack = Struct(f">{width}i").unpack
    return tuple(
        unpack(((row + bias) ^ bias).to_bytes(4 * width, "big"))
        for row in rows.values()
    )
