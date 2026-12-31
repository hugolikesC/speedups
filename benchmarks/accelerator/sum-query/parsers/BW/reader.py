"""Parse a valid single-line integer sum comprehension without executing it."""


def _formula(text, rows):
    # A final close flushes the outer level just like a parenthesized one.
    text = text.replace(" ", "") + ")"
    stack = []
    total = sign = product = None
    i = 0
    while True:
        ch = text[i]
        if ch == "(":
            stack.append((total, sign, product))
            total = sign = product = None
            i += 1
            continue
        if ch in "-0123456789":
            end = i + 1
            while text[end].isdigit():
                end += 1
            value = int(text[i:end])
            i = end
        else:
            bracket = text.index("[", i)
            value = ("col", rows[text[i:bracket]], ord(text[bracket + 1]) - 48)
            i = bracket + 3

        # Fold products immediately. Only an additive operator or a close
        # commits a complete product to the running sum or difference.
        while True:
            if product is not None:
                value = ("*", product, value)
            op = text[i]
            i += 1
            if op == "*":
                product = value
                break
            if total is not None:
                value = (sign, total, value)
            if op != ")":
                total, sign, product = value, op, None
                break
            if not stack:
                return value
            total, sign, product = stack.pop()


def parse(source):
    """Return ordered table names, parent-first predicates and the formula."""
    start = source.index("(") + 1
    # Only a field name ending in 'for' can imitate this first keyword.
    # In that case the next non-space character must be a bracket.
    boundary = source.index("for ", start)
    while True:
        first = boundary + 4
        while source[first] == " ":
            first += 1
        if source[first] != "[":
            break
        boundary = source.index("for ", first)

    # Later keywords require a preceding space except after a field.
    clauses = source[first:source.rindex(")")].replace("]for ", "] for ")
    rows = {}
    names = []
    edges = []
    for i, clause in enumerate(clauses.split(" for ")):
        parts = clause.split(None, 4)
        row = parts[0]
        rows[row] = i
        names.append(parts[2])
        if not i:
            continue
        if len(parts) == 3:
            edges.append((0, 0, "*", 0))
            continue

        # After the first closing bracket the operator is two characters
        # wide exactly when its second character is an equals sign.
        left, _, right = parts[4].replace(" ", "").partition("]")
        width = 1 + (right[1] == "=")
        op = right[:width]
        a = ord(left[-1]) - 48
        b = ord(right[-2]) - 48
        parent = left[:-2]
        if parent == row:
            parent = right[width:-3]
            a, b = b, a
            if op[0] == "<":
                op = ">" + op[1:]
            elif op[0] == ">":
                op = "<" + op[1:]
        edges.append((rows[parent], a, op, b))

    return tuple(names), tuple(edges), _formula(source[start:boundary], rows)
