"""Parse a guaranteed-valid conditional sum into its immutable expression tree."""


def _condition(tokens, i, params, yes):
    # In a plain predicate the names are at offsets 0, 6 and 10.
    # Splitting the comparison into characters gives two possible lengths.
    if tokens[i + 13] == "else":
        op = tokens[i + 11]
        after = i + 14
    elif tokens[i + 14] == "else":
        op = tokens[i + 11] + "="
        after = i + 15
    else:
        # Extra grouping in a test leaves the names and comparison in order.
        coeffs = []
        op = ""
        while True:
            part = tokens[i]
            i += 1
            if part == "else" or part == "0else":
                break
            if part in params:
                coeffs.append(params[part])
            elif part in ("<", ">", "=", "!"):
                op += part
        return ("if", op, *coeffs, yes), i
    return ("if", op, params[tokens[i]], params[tokens[i + 6]],
            params[tokens[i + 10]], yes), after


def parse(source, params):
    # The fixed suffix contains the last 'for', even if a name contains it.
    text = source[source.index("(") + 1:source.rindex("for")] + ")"
    tokens = (text.replace("(", " ( ").replace(")", " ) ").replace("*", " * ")
              .replace("+", " + ").replace("-", " - ").replace("<", " < ")
              .replace(">", " > ").replace("=", " = ").replace("!", " ! ").split())
    rank = {"(": 0, "if": 1, "+": 2, "-": 2, "*": 3}
    stack = [("(",)]
    value = None
    negative = False
    i = 0
    while i < len(tokens):
        part = tokens[i]
        i += 1
        if value is None:
            if part == "(":
                stack.append(("(",))
            elif part == "-":
                negative = True
            elif part == "x":
                value = part
            elif part[0].isdigit():
                if part.endswith("if"):
                    # Some Python versions accept a numeral touching 'if'.
                    i -= 1
                    tokens[i] = "if"
                    part = part[:-2]
                value = -int(part) if negative else int(part)
                negative = False
            else:
                value = params[part]
            continue

        # An incoming 'if' finishes arithmetic but leaves a previous 'if'
        # open. Its entire alternative becomes the previous node's last child.
        minimum = 1 if part == ")" else 3 if part == "*" else 2
        while rank[stack[-1][0]] >= minimum:
            value = stack.pop() + (value,)
        if part == ")":
            stack.pop()
            continue
        if part == "if":
            prefix, i = _condition(tokens, i, params, value)
            stack.append(prefix)
        else:
            stack.append((part, value))
        value = None

    return params["n"], value
