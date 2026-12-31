"""Read a validated affine assignment block without executing Python code."""

from struct import Struct


def _expression(words, rows, end):
    """Consume one sum through its delimiter, accumulating products first."""
    total = 0
    factor = 1
    while True:
        token = next(words)
        value = rows.get(token)
        if value is None:
            if token == "(":
                value = _expression(words, rows, ")")
            elif token == "-":
                value = -int(next(words))
            else:
                value = int(token)
        op = next(words)
        if op == end:
            return total + factor * value
        if op == "*":
            factor *= value
        elif op == "+":
            total += factor * value
            factor = 1
        elif op == "-":
            total += factor * value
            factor = -1
        else:
            raise ValueError("unexpected arithmetic operator")


def parse(source, names):
    """Return affine coefficient rows followed by their offsets in names order."""
    # A polynomial in B = 2**32 encodes each row, with its offset in
    # the units place. Multiplication by a constant preserves this encoding.
    d = len(names)
    rows = {name: 1 << (32 * (d - i)) for i, name in enumerate(names)}

    # Isolate symbols in C string operations. The end marker is outside
    # the input alphabet. An augmented operator becomes two tokens.
    text = (source.rstrip("\n").replace("\n", " | ").replace("=", " = ")
            .replace("+", " + ").replace("-", " - ").replace("*", " * ")
            .replace("(", " ( ").replace(")", " ) ").replace(",", " , "))
    words = iter((text + " |").split())
    for target in words:
        op = next(words)
        if op == "=":
            rows[target] = _expression(words, rows, "|")
        elif op == ",":
            targets = [target]
            while op == ",":
                targets.append(next(words))
                op = next(words)
            if op != "=":
                raise ValueError("expected simultaneous assignment")
            # Materialize the entire right side before changing any row.
            values = [_expression(words, rows, ",") for _ in range(len(targets) - 1)]
            values.append(_expression(words, rows, "|"))
            rows.update(zip(targets, values))
        else:
            if next(words) != "=":
                raise ValueError("expected augmented assignment")
            rhs = _expression(words, rows, "|")
            if op == "+":
                rows[target] += rhs
            elif op == "-":
                rows[target] -= rhs
            elif op == "*":
                rows[target] *= rhs
            else:
                raise ValueError("unknown assignment operator")

    # Bias every coefficient into [0, B), then flip each sign bit to form
    # independent signed 32-bit words. Decode only after all cancellation.
    size = (d + 1) * 4
    bias = int.from_bytes(b"\x80\0\0\0" * (d + 1), "big")
    unpack = Struct(">" + "i" * (d + 1)).unpack
    return tuple(unpack(((rows[name] + bias) ^ bias).to_bytes(size, "big"))
                 for name in names)
