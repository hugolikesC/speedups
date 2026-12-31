"""Read the guaranteed single-line integer comprehension language."""


def _arithmetic(text, rows):
    """One forward scan with a pending sum and product at each nesting level."""
    frame = None
    left = sign = product = None
    pos = 0
    while True:
        ch = text[pos]
        if ch.isalpha():
            end = text.index("[", pos)
            value = ("col", rows[text[pos:end]], ord(text[end + 1]) - 48)
            pos = end + 3
        elif ch == "(" or (ch == "-" and text[pos + 1] == "("):
            negate = ch == "-"
            frame = left, sign, product, negate, frame
            left = sign = product = None
            pos += 2 if negate else 1
            continue
        else:
            # In operand position, a minus belongs to the decimal literal.
            end = pos + 1
            while text[end].isdigit():
                end += 1
            value = int(text[pos:end])
            pos = end

        # Finish each multiplication before considering a lower precedence
        # operator. Closing a group supplies one operand to its outer level.
        while True:
            if product is not None:
                value = ("*", product, value)
            op = text[pos]
            pos += 1
            if op == "*":
                product = value
                break
            if left is not None:
                value = (sign, left, value)
            if op == ")":
                if frame is None:
                    return value
                left, sign, product, negate, frame = frame
                if negate:
                    if type(value) is not int:
                        raise ValueError("Expected a negative integer literal")
                    value = -value
            elif op == "+" or op == "-":
                left = value
                sign = op
                product = None
                break
            else:
                raise ValueError("Expected an arithmetic operator")


def parse(source):
    """Return table names, parent-first edges and the exact binary expression."""
    # Both neighbours of 'in' are identifiers. A space on either side is
    # mandatory, even when other punctuation touches a keyword.
    chunks = source.split(" in ")
    count = len(chunks) - 1
    if not 1 <= count <= 8:
        raise ValueError("Expected one to eight loops")
    head, first = chunks[0].rsplit(None, 1)
    rows = {first: 0}
    # The initial chunk ends in 'for'. A closing sentinel lets the final
    # reductions follow exactly the same path as a parenthesized operand.
    text = head[head.index("(") + 1:-3].replace(" ", "") + ")"
    if count == 1:
        return (chunks[1].rstrip()[:-1].strip(),), (), _arithmetic(text, rows)

    names = []
    edges = []
    for i in range(count):
        clause = chunks[i + 1]
        if i + 1 < count:
            prefix, following = clause.rsplit(None, 1)
            rows[following] = i + 1
            clause = prefix[:-3]  # Drop the next 'for'.
        else:
            clause = clause.rstrip()[:-1]  # Drop the final ')'.
        words = clause.split(None, 2)
        names.append(words[0])
        if len(words) == 1:
            if i:
                edges.append((0, 0, "*", 0))
            continue

        # Removing spaces here is safe. A comparison contains two fields
        # with a one-digit subscript and one operator of length one or two.
        test = words[2].replace(" ", "")
        bracket = test.index("[")
        parent = rows[test[:bracket]]
        a = ord(test[bracket + 1]) - 48
        b = ord(test[-2]) - 48
        start = bracket + 3
        end = start + (2 if test[start + 1] == "=" else 1)
        op = test[start:end]
        if parent == i:
            parent = rows[test[end:-3]]
            a, b = b, a
            if op[0] == "<":
                op = ">" + op[1:]
            elif op[0] == ">":
                op = "<" + op[1:]
        edges.append((parent, a, op, b))

    return tuple(names), tuple(edges), _arithmetic(text, rows)
