"""Parse a valid, bounded ASCII sum comprehension using only builtins."""


def parse(source):
    """Return table names, parent-first edges and the unmodified arithmetic tree."""
    source = source.strip(" ")
    start = source.index("(") + 1
    if source[:start - 1].rstrip(" ") != "sum" or source[-1] != ")":
        raise ValueError("expected sum comprehension")

    # A name such as 'beforefor [0]' can contain 'for ' before its bracket.
    # A genuine loop keyword is followed by a name, never a bracket.
    cut = source.index("for ", start)
    while True:
        tail = cut + 4
        while source[tail] == " ":
            tail += 1
        if source[tail] != "[":
            break
        cut = source.index("for ", tail)

    names = []
    rows = {}
    edges = []
    # A closing subscript may touch the next keyword. All other loop
    # boundaries already have spaces on both sides of the keyword.
    loops = source[tail:-1].replace("]for ", "] for ").split(" for ")
    for child, loop in enumerate(loops):
        words = loop.split(None, 4)
        if len(words) not in (3, 5) or words[1] != "in":
            raise ValueError("expected row and table names")
        row = words[0]
        names.append(words[2])
        if len(words) == 5:
            if not child or words[3] != "if":
                raise ValueError("unexpected condition")
            # In 'a[1]<=b[3]' the middle piece is '1]<=b'.
            left, middle, last = words[4].replace(" ", "").split("[")
            end = 4 if middle[3] == "=" else 3
            op = middle[2:end]
            right = middle[end:]
            a, b = int(middle[0]), int(last[0])
            if left == row:
                if op[0] == "<":
                    op = ">" + op[1:]
                elif op[0] == ">":
                    op = "<" + op[1:]
                edges.append((rows[right], b, op, a))
            elif right == row:
                edges.append((rows[left], a, op, b))
            else:
                raise ValueError("missing child field")
        elif child:
            edges.append((0, 0, "*", 0))
        rows[row] = child

    # Each parenthesis level retains just the pending sum and product.
    # A closing sentinel flushes the outermost level in the same loop.
    text = source[start:cut].replace(" ", "") + ")"
    stack = []
    subtotal = sign = product = None
    i = 0
    while True:
        ch = text[i]
        if ch.isalpha():
            bracket = text.index("[", i)
            atom = ("col", rows[text[i:bracket]], int(text[bracket + 1]))
            i = bracket + 3
        elif ch == "(" or (ch == "-" and text[i + 1] == "("):
            stack.append((subtotal, sign, product, ch))
            subtotal = sign = product = None
            i += 1 if ch == "(" else 2
            continue
        else:
            end = i + 1
            while text[end].isdigit():
                end += 1
            atom = int(text[i:end])
            i = end

        while True:
            if product is not None:
                atom = ("*", product, atom)
            op = text[i]
            i += 1
            if op == "*":
                product = atom
                break
            if subtotal is not None:
                atom = (sign, subtotal, atom)
            if op in ("+", "-"):
                subtotal, sign, product = atom, op, None
                break
            if op != ")":
                raise ValueError("unexpected arithmetic operator")
            if not stack:
                if i != len(text):
                    raise ValueError("unexpected closing parenthesis")
                return tuple(names), tuple(edges), atom
            subtotal, sign, product, opening = stack.pop()
            if opening == "-":
                if type(atom) is not int:
                    raise ValueError("expected integer literal")
                atom = -atom
