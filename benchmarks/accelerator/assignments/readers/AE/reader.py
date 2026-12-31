"""Read bounded affine assignment blocks using one integer per symbolic row."""

from struct import Struct


def _form(text, rows):
    text = text.strip()
    if text in rows:
        return rows[text]
    if text.isdecimal():
        return int(text)
    words = (text.replace("(", " ( ").replace(")", " ) ").replace("*", " * ")
             .replace("+", " + ").replace("-", " - ").split())

    # Each parentheses level keeps the sum of complete terms and the
    # signed product still in progress. Only an integer scalar can scale
    # a nonconstant row under the input contract.
    stack = []
    total, term = 0, 1
    need_factor = True
    for word in words:
        if need_factor:
            if word == "(":
                stack.append((total, term))
                total, term = 0, 1
            elif word == "-":
                term = -term
            elif word in rows:
                term *= rows[word]
                need_factor = False
            elif word.isdecimal():
                term *= int(word)
                need_factor = False
            else:
                raise ValueError("Expected an integer or variable")
        elif word == "*":
            need_factor = True
        elif word == "+" or word == "-":
            total += term
            term = 1 if word == "+" else -1
            need_factor = True
        elif word == ")" and stack:
            inner = total + term
            total, multiplier = stack.pop()
            term = multiplier * inner
        else:
            raise ValueError("Expected a binary operator")
    if need_factor or stack:
        raise ValueError("Incomplete expression")
    return total + term


def parse(source, names):
    # The offset occupies the least significant word. Each variable
    # starts as a different power of the radix, in reverse name order.
    rows = {}
    unit = 1
    bias = 1 << 31
    for name in reversed(names):
        unit <<= 32
        rows[name] = unit
        bias = (bias << 32) | (1 << 31)

    for line in source.split("\n"):
        left, right = line.split("=")
        left = left.rstrip()
        if "," in left:
            updates = {key.strip(): _form(expr, rows)
                       for key, expr in zip(left.split(","), right.split(","), strict=True)}
            rows.update(updates)
        else:
            value = _form(right, rows)
            op = left[-1]
            if op == "+":
                rows[left[:-1].rstrip()] += value
            elif op == "-":
                rows[left[:-1].rstrip()] -= value
            elif op == "*":
                rows[left[:-1].rstrip()] *= value
            else:
                rows[left] = value

    # Bias all coefficients into unsigned range before extracting any
    # words. Flipping each top bit gives ordinary signed 32-bit words.
    layout = Struct(f">{len(names) + 1}i")
    return tuple(layout.unpack(((rows[name] + bias) ^ bias).to_bytes(layout.size, "big"))
                 for name in names)
