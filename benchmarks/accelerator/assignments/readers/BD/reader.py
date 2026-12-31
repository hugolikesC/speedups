"""Read affine assignment blocks directly into integer matrix rows."""

from struct import Struct


def _value(text, rows):
    known = rows.get(text)
    if known is not None:
        return known
    if text.isdecimal():
        return int(text)

    # The total holds complete additive terms. The signed product holds
    # the current term, including any factors before the next parenthesis.
    text += " "
    stack = []
    total, product = 0, 1
    i = 0
    while True:
        if text[i] == "-":
            product = -product
            i += 1
            continue
        if text[i] == "(":
            stack.append((total, product))
            total, product = 0, 1
            i += 1
            continue

        # Every allowed operator and the sentinel sort below ASCII '0'.
        j = i + 1
        while text[j] >= "0":
            j += 1
        word = text[i:j]
        factor = rows.get(word)
        product *= int(word) if factor is None else factor
        op = text[j]
        while op == ")":
            outer, multiplier = stack.pop()
            product = multiplier * (total + product)
            total = outer
            j += 1
            op = text[j]
        if op == " ":
            if stack:
                raise ValueError("unclosed parenthesis")
            return total + product
        if op == "+":
            total += product
            product = 1
        elif op == "-":
            total += product
            product = -1
        elif op != "*":
            raise ValueError("unexpected operator")
        i = j + 1


def parse(source, names):
    """Return affine rows in the original name order, with offsets last."""
    d = len(names)
    rows = {name: 1 << (32 * (d - i)) for i, name in enumerate(names)}
    for line in source.replace(" ", "").splitlines():
        target, _, rhs = line.partition("=")
        if "," in target:
            # Finish every read using the old rows before updating any.
            values = [_value(part, rows) for part in rhs.split(",")]
            rows.update(zip(target.split(","), values))
            continue
        value = _value(rhs, rows)
        op = target[-1]
        if op in "+-*":
            target = target[:-1]
            before = rows[target]
            if op == "+":
                value = before + value
            elif op == "-":
                value = before - value
            else:
                value = before * value
        rows[target] = value

    # Bias all digits into [0, 2**32), then toggle each sign bit to get
    # the corresponding signed representation without cross-digit borrow.
    width = d + 1
    bias = int.from_bytes(b"\x80\0\0\0" * width, "big")
    unpack = Struct(">" + str(width) + "i").unpack
    size = 4 * width
    return tuple(unpack(((rows[name] + bias) ^ bias).to_bytes(size, "big"))
                 for name in names)
