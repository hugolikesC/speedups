"""Read one valid ASCII sum comprehension without executing it."""


def parse(source):
    """Return table names, parent-first edges and the exact arithmetic tree."""
    # A space-delimited 'in' occurs exactly once per loop. The preceding
    # fragment ends in 'for NAME', even when 'for' touches a closing bracket.
    names = source[:source.rindex(")")].split(" in ")
    prefix, row = names.pop(0).rsplit(None, 1)
    rows = {row: 0}
    edges = []
    last = len(names) - 1
    for child, clause in enumerate(names):
        if child < last:
            head, row = clause.rsplit(None, 1)
            rows[row] = child + 1
            clause = head[:-3]  # Drop just the next 'for'.
        if child:
            clause, marker, test = clause.partition(" if ")
            if marker:
                # Each compact field ends in exactly three characters, [k].
                first, rest = test.replace(" ", "").split("]", 1)
                width = 2 if rest[1] == "=" else 1
                left = rows[first[:-2]]
                right = rows[rest[width:-3]]
                a = ord(first[-1]) - 48
                b = ord(rest[-2]) - 48
                op = rest[:width]
                if left == child:
                    left, a, b = right, b, a
                    match op:
                        case "<":
                            op = ">"
                        case "<=":
                            op = ">="
                        case ">":
                            op = "<"
                        case ">=":
                            op = "<="
                edges.append((left, a, op, b))
            else:
                edges.append((0, 0, "*", 0))
        names[child] = clause.strip()

    # The final ')' is a sentinel for finishing the outermost expression.
    text = prefix[prefix.index("(") + 1:-3].replace(" ", "") + ")"
    pos = 0
    frame = None
    total = sign = product = None
    while True:
        ch = text[pos]
        if ch == "(" or (ch == "-" and text[pos + 1] == "("):
            frame = (frame, total, sign, product, ch == "-")
            total = sign = product = None
            pos += 1 if ch == "(" else 2
            continue
        if ch == "-" or ch.isdigit():
            end = pos + 1
            while text[end].isdigit():
                end += 1
            value = int(text[pos:end])
            pos = end
        else:
            bracket = text.index("[", pos)
            value = ("col", rows[text[pos:bracket]], ord(text[bracket + 1]) - 48)
            pos = bracket + 3

        # Fold each product before extending the left-associated sum.
        # A closed group becomes a single operand in the previous frame.
        while True:
            if product is not None:
                value = ("*", product, value)
            op = text[pos]
            pos += 1
            if op == "*":
                product = value
                break
            if total is not None:
                value = (sign, total, value)
            if op != ")":
                total, sign, product = value, op, None
                break
            if frame is None:
                return tuple(names), tuple(edges), value
            frame, total, sign, product, negative = frame
            if negative:
                value = -value
