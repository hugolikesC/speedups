"""Read a valid affine assignment block using exact packed integers."""

from struct import Struct


def _read(words, values):
    size = len(words)
    if size == 1:
        word = words[0]
        return int(word) if word.isdecimal() else values[word]
    if size == 2 and words[0] == "-":
        return -int(words[1])
    if size == 3:
        a, op, b = words
        if a == "(":
            return int(op) if op.isdecimal() else values[op]
        x = int(a) if a.isdecimal() else values[a]
        y = int(b) if b.isdecimal() else values[b]
        if op == "+":
            return x + y
        if op == "-":
            return x - y
        if op == "*":
            return x * y
        raise ValueError("unsupported arithmetic")

    # Keep the sum of finished terms and the signed, unfinished product.
    # Opening a group saves both until its entire value can be multiplied in.
    stack = []
    total = 0
    term = 1
    need_factor = True
    for word in words:
        if word == "*":
            need_factor = True
        elif word == "+":
            total += term
            term = 1
            need_factor = True
        elif word == "-":
            if need_factor:
                term = -term
            else:
                total += term
                term = -1
            need_factor = True
        elif word == "(":
            stack.append((total, term))
            total = 0
            term = 1
            need_factor = True
        elif word == ")":
            group = total + term
            total, term = stack.pop()
            term *= group
            need_factor = False
        else:
            term *= int(word) if word.isdecimal() else values[word]
            need_factor = False
    return total + term


def parse(source, names):
    """Return coefficients in caller order followed by each row's offset."""
    d = len(names)
    values = {name: 1 << (32 * (d - i)) for i, name in enumerate(names)}
    spaced = (source.replace("+", " + ").replace("-", " - ").replace("*", " * ")
              .replace("(", " ( ").replace(")", " ) "))
    for line in spaced.splitlines():
        lhs, rhs = line.split("=")
        if "," in lhs:
            # Materialize every right side before changing the dictionary.
            results = [_read(part.split(), values) for part in rhs.split(",")]
            for target, result in zip(lhs.split(","), results):
                values[target.strip()] = result
        else:
            name = lhs.rstrip()
            op = name[-1]
            result = _read(rhs.split(), values)
            if op == "+":
                values[name[:-1].rstrip()] += result
            elif op == "-":
                values[name[:-1].rstrip()] -= result
            elif op == "*":
                values[name[:-1].rstrip()] *= result
            else:
                values[name] = result

    # Adding the sign bits makes each base-2^32 digit nonnegative. Flipping
    # them next yields independent signed words, even for negative offsets.
    width = d + 1
    bias = int.from_bytes(b"\x80\x00\x00\x00" * width, "big")
    unpack = Struct(f">{width}i").unpack
    length = width * 4
    return tuple(unpack(((values[name] + bias) ^ bias).to_bytes(length, "big"))
                 for name in names)
