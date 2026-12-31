"""Read bounded affine assignments using signed base-2**21 digits."""


def _expression(text, rows):
    """Read one right-hand expression in the promised arithmetic grammar."""
    value = rows.get(text)
    if value is not None:
        return value
    if text.isdecimal() or (text.startswith("-") and text[1:].isdecimal()):
        return int(text)

    tokens = (text.replace("(", " ( ").replace(")", " ) ")
              .replace("+", " + ").replace("-", " - ").replace("*", " * "))
    # Each level holds completed additive terms and the current signed
    # product. A parenthesized expression supplies one factor to its parent.
    stack = []
    total, product = 0, 1
    need_factor = True
    for word in tokens.split():
        if need_factor:
            if word == "(":
                stack.append((total, product))
                total, product = 0, 1
            elif word == "-":
                product = -product
            else:
                x = rows.get(word)
                product *= int(word) if x is None else x
                need_factor = False
        elif word == "*":
            need_factor = True
        elif word == "+" or word == "-":
            total += product
            product = 1 if word == "+" else -1
            need_factor = True
        elif word == ")" and stack:
            factor = total + product
            total, product = stack.pop()
            product *= factor
        else:
            raise ValueError("unexpected arithmetic token")
    if need_factor or stack:
        raise ValueError("unfinished expression")
    return total + product


def parse(source, names):
    """Return the exact step matrix for a valid bounded affine block."""
    # A literal occupies the units place. Input i occupies place i+1.
    rows = {name: 1 << (21 * i) for i, name in enumerate(names, 1)}
    for line in source.replace(" ", "").splitlines():
        targets, _, rhs = line.partition("=")
        if "," in targets:
            # Finish every read before changing any target.
            values = [_expression(part, rows) for part in rhs.split(",")]
            rows.update(zip(targets.split(","), values))
            continue

        value = _expression(rhs, rows)
        op = targets[-1]
        if op == "+":
            rows[targets[:-1]] += value
        elif op == "-":
            rows[targets[:-1]] -= value
        elif op == "*":
            rows[targets[:-1]] *= value
        else:
            rows[targets] = value

    d = len(names)
    zeros = (0,) * d
    unit = zeros + (1,) + zeros
    matrix = []
    for i, name in enumerate(names):
        value = rows[name]
        if value == 1 << (21 * (i + 1)):
            left = d - i
            matrix.append(unit[left:left + d + 1])
            continue
        row = [0] * (d + 1)
        column = -1  # Put the units digit in the final offset column.
        while value:
            # Recover the signed low digit and subtract it before shifting.
            # Only final coefficients must fit, not intermediate products.
            biased = value + (1 << 20)
            row[column] = (biased & ((1 << 21) - 1)) - (1 << 20)
            value = biased >> 21
            column += 1
        matrix.append(tuple(row))
    return tuple(matrix)
