"""Read validated affine assignments using exact packed integer values."""


def _value(text, fields):
    # Bare variables are common in parallel moves and augmented updates.
    known = fields.get(text)
    if known is not None:
        return known
    if text.isdecimal():
        return int(text)

    text += ")"
    groups = []
    pos = total = 0
    factor = 1
    while True:
        while True:
            lead = text[pos]
            if lead == "(":
                groups.append((total, factor))
                total, factor = 0, 1
            elif lead == "-":
                factor = -factor
            else:
                break
            pos += 1

        # All name and decimal characters sort above the delimiters.
        end = pos + 1
        while text[end] >= "0":
            end += 1
        token = text[pos:end]
        value = fields.get(token)
        if value is None:
            value = int(token)
        pos = end

        while True:
            op = text[pos]
            pos += 1
            if op == "*":
                factor *= value
                break
            total += factor * value
            if op == "+":
                factor = 1
                break
            if op == "-":
                factor = -1
                break
            if op != ")":
                raise ValueError("unexpected operator")
            if not groups:
                if pos != len(text):
                    raise ValueError("unexpected closing parenthesis")
                return total
            value = total
            total, factor = groups.pop()


def parse(source, names):
    # The constant occupies the low digit. Each initial field has its
    # own higher digit in base 2**21. No truncation occurs during parsing.
    fields = {name: 1 << (21 * i) for i, name in enumerate(names, 1)}
    for line in source.replace(" ", "").splitlines():
        left, right = line.split("=")
        if "," in left:
            # Finish every read before changing even the first target.
            values = [_value(term, fields) for term in right.split(",")]
            fields.update(zip(left.split(","), values))
        else:
            value = _value(right, fields)
            op = left[-1]
            if op == "+":
                fields[left[:-1]] += value
            elif op == "-":
                fields[left[:-1]] -= value
            elif op == "*":
                fields[left[:-1]] *= value
            else:
                fields[left] = value

    # Add half the radix at every position. Each final signed coefficient
    # now occupies one unsigned digit, including negative offsets.
    d = len(names)
    half = 1 << 20
    mask = (1 << 21) - 1
    bias = (((1 << (21 * (d + 1))) - 1) // mask) << 20
    columns = range(-1, d)
    rows = []
    for name in names:
        packed = fields[name] + bias
        row = [0] * (d + 1)
        for i in columns:
            row[i] = (packed & mask) - half
            packed >>= 21
        rows.append(tuple(row))
    return tuple(rows)
