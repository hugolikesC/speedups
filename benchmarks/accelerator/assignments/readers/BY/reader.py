"""Read a valid straight-line affine assignment block as coefficient rows."""

from struct import Struct


def _form(text, rows):
    # Names and literals need no token list.
    value = rows.get(text)
    if value is not None:
        return value
    if text.isdecimal() or (text[0] == "-" and text[1:].isdecimal()):
        return int(text)

    words = text.replace("+", " + ").replace("-", " - ").replace("*", " * ")
    if "(" in words:
        words = words.replace("(", " ( ").replace(")", " ) ")
    tokens = words.split()
    if len(tokens) == 3 and tokens[0] not in ("(", "-"):
        # A single operation between two unsigned literals or names.
        left, op, right = tokens
        a = rows.get(left)
        b = rows.get(right)
        if a is None:
            a = int(left)
        if b is None:
            b = int(right)
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        return a * b

    stack = []
    total = 0
    product = 1
    need_atom = True
    for word in tokens:
        if word == "*":
            need_atom = True
        elif word == "+":
            total += product
            product = 1
            need_atom = True
        elif word == "-":
            if need_atom:
                product = -product
            else:
                total += product
                product = -1
                need_atom = True
        elif word == "(":
            stack.append((total, product))
            total, product = 0, 1
            need_atom = True
        elif word == ")":
            subtotal = total + product
            total, product = stack.pop()
            product *= subtotal
            need_atom = False
        else:
            value = rows.get(word)
            product *= int(word) if value is None else value
            need_atom = False
    return total + product


def parse(source, names):
    """Return the exact affine rows in names order, with offsets last."""
    # An input column is a power of 2**40. The constant has weight one.
    # Affine operations on these encodings need only integer arithmetic.
    rows = {}
    unit = 1
    guard = 1 << 32
    for name in reversed(names):
        unit <<= 40
        rows[name] = unit
        guard = (guard << 40) + (1 << 32)

    for line in source.replace(" ", "").splitlines():
        target, rhs = line.split("=")
        if "," in target:
            # No valid expression contains a comma, even within parentheses.
            # Finish reading the entire old row set before any replacement.
            values = [_form(part, rows) for part in rhs.split(",")]
            rows.update(zip(target.split(","), values))
            continue
        value = _form(rhs, rows)
        op = target[-1]
        if op == "+":
            target = target[:-1]
            value = rows[target] + value
        elif op == "-":
            target = target[:-1]
            value = rows[target] - value
        elif op == "*":
            target = target[:-1]
            value = rows[target] * value
        rows[target] = value

    # Adding 2**32 per field absorbs all negative borrows. The low four
    # bytes then give its signed value. Decode only after all cancellation.
    layout = Struct(">" + "xi" * (len(names) + 1))
    unpack, size = layout.unpack, layout.size
    return tuple(unpack((rows[name] + guard).to_bytes(size, "big")) for name in names)
