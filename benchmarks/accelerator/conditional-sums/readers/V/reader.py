"""Iterative reader for the restricted, valid conditional sum grammar."""


def _guard(words, i, params):
    # Without extra grouping the left side is exactly eleven tokens.
    # a * x * x + b * x + c
    j = i + 11
    if words[j] in ("<", ">", "=", "!"):
        a, b, c = words[i], words[i + 6], words[i + 10]
    else:
        # Parentheses can move the coefficients but cannot reorder them.
        names = []
        j = i
        while words[j] not in ("<", ">", "=", "!"):
            name = words[j]
            if name != "x" and name[0].isalpha():
                names.append(name)
            j += 1
        a, b, c = names
    op = words[j]
    j += 1
    if words[j] == "=":
        op += "="
        j += 1
    while words[j] not in ("else", "0else"):
        j += 1
    return ("if", op, params[a], params[b], params[c]), j + 1


def parse(source, params):
    # Keep the opening parenthesis as an operator barrier. Close it at
    # the comprehension's final 'for', even if names contain 'for'.
    text = source[source.index("("):source.rindex("for")] + ")"
    words = (text.replace("(", " ( ").replace(")", " ) ")
             .replace("+", " + ").replace("-", " - ").replace("*", " * ")
             .replace("<", " < ").replace(">", " > ")
             .replace("!", " ! ").replace("=", " = ").split())
    ops = []
    values = []
    i = 0
    after_value = negative = False
    while i < len(words):
        word = words[i]
        i += 1
        if word == "(":
            ops.append(word)
            after_value = False
            continue
        if word == "-" and not after_value:
            negative = True
            continue
        if word[0].isdigit():
            adjacent_if = word.endswith("if")
            value = int(word[:-2] if adjacent_if else word)
            if negative:
                value = -value
                negative = False
            values.append(value)
            if not adjacent_if:
                after_value = True
                continue
            word = "if"
        elif word != "if" and word[0].isalpha():
            values.append("x" if word == "x" else params[word])
            after_value = True
            continue

        # Multiplication only closes an earlier multiplication. All
        # other incoming operators close every pending arithmetic node.
        while ops[-1] == "*" or (word != "*" and ops[-1] in ("+", "-")):
            right = values.pop()
            values[-1] = (ops.pop(), values[-1], right)

        if word == ")":
            # Pending conditionals associate to the right. Each saved
            # predicate receives the original yes and no subtrees.
            while ops[-1] != "(":
                no = values.pop()
                values[-1] = ops.pop() + (values[-1], no)
            ops.pop()
            after_value = True
        else:
            if word == "if":
                word, i = _guard(words, i, params)
            ops.append(word)
            after_value = False
    return params["n"], values[0]
