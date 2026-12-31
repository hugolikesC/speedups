"""Read a valid conditional sum without evaluating it."""


def _guard(words, i, params, yes):
    # In a * x * x + b * x + c the names occupy positions 0, 6 and 10.
    # Parentheses only add tokens. If present before the comparison, pick
    # out the three names in order instead. The index x is never a parameter.
    if words[i + 11] in ("<", ">", "!", "="):
        a, b, c = params[words[i]], params[words[i + 6]], params[words[i + 10]]
        i += 11
    else:
        coefficients = []
        while words[i] not in ("<", ">", "!", "="):
            name = words[i]
            if name in params:
                coefficients.append(params[name])
            i += 1
        a, b, c = coefficients

    relation = words[i]
    i += 1
    if words[i] == "=":
        relation += "="
        i += 1
    # The right side is always zero, possibly enclosed in parentheses.
    while words[i] not in ("else", "0else"):
        i += 1
    return i + 1, ("if", relation, a, b, c, yes)


def parse(source, params):
    # Punctuation is disjoint from both decimal literals and identifiers.
    # Keep words intact so that names such as gift and fee_if stay names.
    for symbol, padded in (
        ("(", " ( "), (")", " ) "), ("+", " + "), ("-", " - "), ("*", " * "),
        ("<", " < "), (">", " > "), ("=", " = "), ("!", " ! "),
    ):
        source = source.replace(symbol, padded)
    words = source.split()
    i = words.index("sum") + 1
    stack = []
    value = None
    negative = False
    while True:
        word = words[i]
        i += 1
        if word == "(":
            stack.append((0, ()))
            continue
        if value is None:
            if word == "-":
                negative = True
                continue
            if word == "x":
                value = word
            elif word[0].isdigit():
                # A decimal adjacent to a keyword has a numeric prefix.
                if not word[-1].isdigit():
                    size = 2 if word.endswith("if") else 3
                    i -= 1
                    words[i] = word[-size:]
                    word = word[:-size]
                value = int(word)
                if negative:
                    value = -value
                    negative = False
            else:
                value = params[word]
            continue

        # Pending prefixes have ranks 3 for products, 2 for sums and
        # differences, 1 for conditionals and 0 for parentheses.
        if word == "*":
            threshold = 3
        elif word in (")", "for"):
            threshold = 1
        else:
            threshold = 2
        while stack[-1][0] >= threshold:
            value = stack.pop()[1] + (value,)

        if word == ")":
            stack.pop()
            continue
        if word == "for":
            return params["n"], value
        if word == "if":
            # A new conditional leaves earlier conditional prefixes open.
            i, prefix = _guard(words, i, params, value)
            stack.append((1, prefix))
        else:
            stack.append((threshold, (word, value)))
        value = None
