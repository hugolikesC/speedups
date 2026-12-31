"""Read the specified affine assignment language without executing source."""

from struct import Struct


def _expression(text, rows):
    value = rows.get(text)
    if value is not None:
        return value
    if text.isdigit() or (text[0] == "-" and text[1:].isdigit()):
        return int(text)

    # Fold the signed products into a running sum. All tokens belong to
    # the restricted grammar and spaces have already been removed.
    words = text.replace("+", " + ").replace("-", " - ")
    if "*" in text:
        words = words.replace("*", " * ")
    if "(" in text:
        words = words.replace("(", " ( ").replace(")", " ) ")
        stack = []
    total = 0
    product = 1
    need_factor = True
    # A minus at the start of a factor negates the pending product.
    for word in words.split():
        if word == "+":
            total += product
            product = 1
            need_factor = True
        elif word == "-":
            if need_factor:
                product = -product
            else:
                total += product
                product = -1
            need_factor = True
        elif word == "*":
            need_factor = True
        elif word == "(":
            stack.append((total, product))
            total = 0
            product = 1
            need_factor = True
        elif word == ")":
            group = total + product
            total, product = stack.pop()
            product *= group
            need_factor = False
        else:
            value = rows.get(word)
            product *= int(word) if value is None else value
            need_factor = False
    return total + product


def parse(source, names):
    """Return coefficient rows followed by their offsets for a valid block."""
    d = len(names)
    # Variables occupy descending powers of 2**32. The constant occupies
    # the units place. Never truncate or extract fields during arithmetic.
    rows = {name: 1 << (32 * (d - i)) for i, name in enumerate(names)}
    for line in source.replace(" ", "").splitlines():
        left, right = line.split("=")
        if "," in left:
            values = [_expression(part, rows) for part in right.split(",")]
            rows.update(zip(left.split(","), values))
            continue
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

    # Bias each signed coefficient into its own unsigned field. Flipping
    # each sign bit then gives the usual signed 32-bit representation.
    size = 4 * (d + 1)
    bias = int.from_bytes(b"\x80\x00\x00\x00" * (d + 1), "big")
    unpack = Struct(">" + "i" * (d + 1)).unpack
    return tuple(unpack(((v + bias) ^ bias).to_bytes(size, "big"))
                 for v in rows.values())
