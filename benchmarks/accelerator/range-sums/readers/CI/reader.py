"""Read guaranteed range sums without importing a parser or generating code."""


def read(source, params):
    # Spaces delimit the keyword even when an identifier contains "for".
    head, *loops = source.split(" for ")
    symbols = params.copy()
    bounds = []
    for index, loop in enumerate(loops):
        name, _, call = loop.split(None, 2)
        stop = call.partition("(")[2].replace(" ", "").rstrip(")")
        row = [0] * (index + 1)
        for term in stop.split("+"):
            if "*" in term:
                scale, key = term.split("*")
                row[1 + symbols[key][1]] += int(scale)
            else:
                value = symbols.get(term)
                if value is None:
                    row[0] += int(term)
                elif type(value) is int:
                    row[0] += value
                else:
                    row[1 + value[1]] += 1
        bounds.append(tuple(row))
        symbols[name] = ("var", index)

    # At each depth hold the additive prefix, its pending sign, and the
    # product to the left of the next operand. None denotes absence, not 0.
    body = head.partition("(")[2]
    words = (body.replace("(", " ( ").replace(")", " ) ")
             .replace("+", " + ").replace("-", " - ").replace("*", " * "))
    tokens = iter(words.split())
    stack = []
    left = sign = factor = None
    while True:
        word = next(tokens)
        if word == "(":
            stack.append((left, sign, factor))
            left = sign = factor = None
            continue
        if word == "-":
            value = -int(next(tokens))
        else:
            value = symbols.get(word)
            if value is None:
                value = int(word)
        while True:
            if factor is not None:
                value = ("*", factor, value)
            op = next(tokens, None)
            if op == "*":
                factor = value
                break
            if sign is not None:
                value = (sign, left, value)
            if op is None:
                return tuple(bounds), value
            if op == ")":
                left, sign, factor = stack.pop()
                continue
            left, sign, factor = value, op, None
            break
