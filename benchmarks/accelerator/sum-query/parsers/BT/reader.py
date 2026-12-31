"""Parse a valid restricted sum comprehension without evaluating it."""


def parse(source):
    # A name such as "account_for [0]" can contain the first "for ".
    # Only a clause has an identifier as the next token after that space.
    split = source.index("for ")
    while source[split - 1] not in " ])":
        after = split + 4
        while source[after] == " ":
            after += 1
        if source[after].isalpha():
            break
        split = source.index("for ", after)

    # Brackets act as separators even when a field touches the next keyword.
    tail = source[split:source.rindex(")")]
    words = tail.replace("[", " ").replace("]", " ").split()
    # No two identifiers or numbers can touch inside the formula.
    text = source[source.index("(") + 1:split].replace(" ", "")
    size = len(words)
    if size == 4:
        # A single bare field or literal needs neither a binding map nor stacks.
        if text[-1] == "]" and text[:-3] == words[1]:
            return (words[3],), (), ("col", 0, int(text[-2]))
        if text.isdigit() or (text[0] == "-" and text[1:].isdigit()):
            return (words[3],), (), int(text)

    rows = {words[1]: 0}
    names = [words[3]]
    edges = []
    i = 4
    while i < size:
        row = words[i + 1]
        rows[row] = len(names)
        names.append(words[i + 3])
        i += 4
        if i == size or words[i] != "if":
            edges.append((0, 0, "*", 0))
            continue

        left = words[i + 1]
        a = int(words[i + 2])
        op = words[i + 3]
        i += 4
        # For "u[0]<=v[1]" the split left "<=v" together.
        width = 2 if op[1:2] == "=" else 1
        if len(op) > width:
            right = op[width:]
            op = op[:width]
        else:
            right = words[i]
            i += 1
        b = int(words[i])
        i += 1
        if left == row:
            if op[0] == "<":
                op = ">" + op[1:]
            elif op[0] == ">":
                op = "<" + op[1:]
            edges.append((rows[right], b, op, a))
        else:
            edges.append((rows[left], a, op, b))

    end = len(text)
    operators = []
    values = []
    i = 0
    while True:
        # A minus here can only negate an integer literal.
        negative = False
        while text[i] in "(-":
            if text[i] == "(":
                operators.append("(")
            else:
                negative = True
            i += 1
        if text[i].isalpha():
            bracket = text.index("[", i)
            values.append(("col", rows[text[i:bracket]], int(text[bracket + 1])))
            i = bracket + 3
        else:
            start = i
            i += 1
            while i < end and text[i].isdigit():
                i += 1
            value = int(text[start:i])
            values.append(-value if negative else value)

        # Reduce equal precedence too, preserving left association.
        # Closing parentheses and end of input drain the current level.
        while True:
            incoming = text[i] if i < end else ""
            while operators and operators[-1] != "(":
                if incoming == "*" and operators[-1] != "*":
                    break
                right_value = values.pop()
                values[-1] = (operators.pop(), values[-1], right_value)
            if i == end:
                return tuple(names), tuple(edges), values[0]
            i += 1
            if incoming != ")":
                operators.append(incoming)
                break
            operators.pop()
