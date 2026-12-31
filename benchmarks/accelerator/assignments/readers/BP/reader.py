"""Read one valid affine assignment block without running source text."""

from struct import Struct


def _value(text, rows):
    """Reduce scalar literals and packed rows using ordinary precedence."""
    found = rows.get(text)
    if found is not None:
        return found
    if text.isdigit() or (text[0] == "-" and text[1:].isdigit()):
        return int(text)

    # Most ungrouped expressions have a single binary operator. Splitting
    # at any plus is safe. Subtraction must split at the last binary minus.
    if "(" not in text:
        if "+" in text:
            left, right = text.split("+", 1)
            return _value(left, rows) + _value(right, rows)
        minus = text.rfind("-")
        while minus > 0 and text[minus - 1] in "*-":
            minus = text.rfind("-", 0, minus)
        if minus > 0:
            return _value(text[:minus], rows) - _value(text[minus + 1:], rows)
        if "*" in text:
            left, right = text.split("*", 1)
            return _value(left, rows) * _value(right, rows)
        raise ValueError("expected an affine operand")

    # A group has a sum of finished terms and one pending signed product.
    # Save both at an opening parenthesis. The completed inner sum becomes
    # one factor in the enclosing product.
    tokens = (text.replace("(", " ( ").replace(")", " ) ")
              .replace("+", " + ").replace("-", " - ").replace("*", " * "))
    stack = []
    total, product, need_factor = 0, 1, True
    for token in tokens.split():
        if token == "(":
            stack.append((total, product))
            total, product, need_factor = 0, 1, True
        elif token == ")":
            factor = total + product
            total, product = stack.pop()
            product *= factor
            need_factor = False
        elif token == "*":
            need_factor = True
        elif token == "-" and need_factor:
            product = -product
        elif token == "+" or token == "-":
            total += product
            product = 1 if token == "+" else -1
            need_factor = True
        else:
            value = rows.get(token)
            product *= int(token) if value is None else value
            need_factor = False
    return total + product


def _single(left, number, names):
    """A single literal update changes only one identity row."""
    op = left[-1]
    scale, offset = 1, number
    if op in "+-*":
        left = left[:-1]
        if op == "-":
            offset = -number
        elif op == "*":
            scale, offset = number, 0
    else:
        scale = 0
    n = len(names)
    if n == 1:
        return ((scale, offset),)
    zeros = (0,) * n
    basis = zeros + (1,) + zeros
    matrix = [basis[i:i + n + 1] for i in range(n, 0, -1)]
    i = names.index(left)
    matrix[i] = (0,) * i + (scale,) + (0,) * (n - i - 1) + (offset,)
    return tuple(matrix)


def parse(source, names):
    text = source.replace(" ", "")
    if "\n" not in text and text[-1].isdigit():
        left, _, right = text.partition("=")
        if right.isdigit() or (right[0] == "-" and right[1:].isdigit()):
            return _single(left, int(right), names)

    # The row (a0, ..., aN, c) is represented by its polynomial value
    # in base 2**32, with c in the units place. A constant stays a scalar.
    n = len(names)
    rows = {name: 1 << (32 * (n - i)) for i, name in enumerate(names)}
    for line in text.split("\n"):
        left, _, right = line.partition("=")
        if "," in left:
            # Force the whole right side before changing any name.
            pending = [_value(word, rows) for word in right.split(",")]
            rows.update(zip(left.split(","), pending))
            continue
        value = _value(right, rows)
        op = left[-1]
        if op == "+":
            rows[left[:-1]] += value
        elif op == "-":
            rows[left[:-1]] -= value
        elif op == "*":
            rows[left[:-1]] *= value
        else:
            rows[left] = value

    # Bias final coefficients into [0, 2**32), then flip the sign bit in
    # each field to read standard signed integers. Never decode intermediates.
    width = n + 1
    bias = int.from_bytes(b"\x80\0\0\0" * width, "big")
    unpack = Struct(f">{width}i").unpack
    size = 4 * width
    return tuple(unpack(((row + bias) ^ bias).to_bytes(size, "big"))
                 for row in rows.values())
