"""Read a valid single-line ASCII sum comprehension without running it."""


def parse(source):
    # Both neighbours of the keyword "in" are identifiers. The two spaces
    # must therefore exist, even if every optional space has been removed.
    parts = source.encode("ascii").rstrip().split(b" in ")
    header, row = parts[0].rsplit(None, 1)
    names = []
    edges = []
    rows = {}
    last = len(parts) - 2
    for i in range(last + 1):
        rows[row] = i
        if i == last:
            clause = parts[i + 1][:-1]  # Remove the closing parenthesis.
        else:
            clause, row = parts[i + 1].rsplit(None, 1)
            clause = clause[:-3]  # Remove the next "for".
        fields = clause.split(None, 1)
        names.append(fields[0].decode("ascii"))
        if not i:
            continue
        if len(fields) == 1:
            edges.append((0, 0, "*", 0))
            continue

        # With spaces removed the suffix has the form ifr[k]OPs[h].
        test = fields[1].replace(b" ", b"")
        bracket = test.index(91, 2)
        parent = rows[test[2:bracket]]
        a = test[bracket + 1] - 48
        b = test[-2] - 48
        start = bracket + 3
        end = start + 1 + (test[start + 1] == 61)
        op = test[start:end].decode("ascii")
        if parent == i:
            parent = rows[test[end:-3]]
            a, b = b, a
            if op[0] == "<":
                op = ">=" if op == "<=" else ">"
            elif op[0] == ">":
                op = "<=" if op == ">=" else "<"
        edges.append((parent, a, op, b))

    # Keep the first "for" as an end marker at an operator position.
    code = header.replace(b" ", b"")
    pos = 4  # Just past "sum(".
    stack = []
    left = sign = product = None
    while True:
        token = code[pos]
        if token == 40:  # (
            stack.append((left, sign, product))
            left = sign = product = None
            pos += 1
            continue
        if token <= 57:  # A digit or the minus sign of a literal.
            first = pos
            pos += 1
            while 48 <= code[pos] <= 57:
                pos += 1
            value = int(code[first:pos])
        else:
            bracket = code.index(91, pos)
            value = ("col", rows[code[pos:bracket]], code[bracket + 1] - 48)
            pos = bracket + 3

        # Complete products before reducing the pending addition or subtraction.
        # A closed group is itself an operand in the enclosing context.
        while True:
            if product is not None:
                value = ("*", product, value)
                product = None
            token = code[pos]
            pos += 1
            if token == 42:  # *
                product = value
                break
            if left is not None:
                value = (sign, left, value)
            if token == 41:  # )
                left, sign, product = stack.pop()
                continue
            if token == 102:  # f in for
                return tuple(names), tuple(edges), value
            left = value
            sign = "+" if token == 43 else "-"
            break
