"""Read valid affine assignment blocks with exact positional arithmetic."""

from struct import Struct


def _expression(tokens, rows):
    # A nested call consumes its closing parenthesis. At top level the
    # delimiter is either a comma or the end of the line.
    total = 0
    factor = 1
    while True:
        token = next(tokens)
        if token == "-":
            factor = -factor
            token = next(tokens)
        if token == "(":
            value = _expression(tokens, rows)
        else:
            value = rows.get(token)
            if value is None:
                value = int(token)
        product = factor * value
        op = next(tokens, None)
        if op == "*":
            factor = product
            continue
        total += product
        if op == "+":
            factor = 1
        elif op == "-":
            factor = -1
        else:
            return total


def parse(source, names):
    # At radix 2**32 each input is one place value. A literal stays in
    # the units place. All arithmetic uses unrestricted Python integers.
    d = len(names)
    rows = {name: 1 << (32 * (d - i)) for i, name in enumerate(names)}
    text = (source.replace("=", " = ").replace(",", " , ")
            .replace("+", " + ").replace("-", " - ").replace("*", " * ")
            .replace("(", " ( ").replace(")", " ) "))
    for line in text.split("\n"):
        tokens = iter(line.split())
        target = next(tokens)
        op = next(tokens)
        if op == ",":
            targets = [target]
            while op == ",":
                targets.append(next(tokens))
                op = next(tokens)
            # Read all values before changing any binding.
            values = [_expression(tokens, rows) for _ in targets]
            rows.update(zip(targets, values))
        else:
            if op != "=":
                next(tokens)  # the equals sign of an augmented assignment
            value = _expression(tokens, rows)
            if op == "+":
                rows[target] += value
            elif op == "-":
                rows[target] -= value
            elif op == "*":
                rows[target] *= value
            else:
                rows[target] = value

    # Concatenate rows by arithmetic addition, including negative rows.
    # Rebinding an existing key leaves it in the original names order.
    width = d + 1
    bits = width * 32
    block = 0
    for row in rows.values():
        block = (block << bits) + row

    # Adding the sign bits biases every final coefficient into [0, 2**32).
    # Flip those bits back to obtain separate signed two's-complement words.
    words = width * d
    sign = int.from_bytes(b"\x80\0\0\0" * words, "big")
    data = ((block + sign) ^ sign).to_bytes(4 * words, "big")
    return tuple(Struct(">" + "i" * width).iter_unpack(data))
