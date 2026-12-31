"""Read the restricted sum expression as immutable data."""


def _condition(words, start, params):
    # The ten tokens preceding c are a * x * x + b * x + .
    # The comparison and zero occupy either one word or two.
    if words[start + 12] == "else":
        resume = start + 13
    elif words[start + 13] == "else":
        resume = start + 14
    else:
        # Parentheses around a condition or its terms have no bearing on
        # the three fixed coefficient positions. Strip only in this test.
        terms = []
        resume = start
        while True:
            word = words[resume]
            resume += 1
            if word == "else":
                break
            if word in ("(", ")"):
                continue
            if word[0] in "<>=!0" and word.endswith("0else"):
                terms.append(word[:-4])
                break
            terms.append(word)
        words, start = terms, 0
    op = words[start + 11].removesuffix("0")
    a = params[words[start]]
    b = params[words[start + 6]]
    c = params[words[start + 10]]
    return op, a, b, c, resume


def _expression(words, pos, params):
    # Fold products before adding their terms. A closing parenthesis
    # belongs to this call, including when its last term is conditional.
    left = product = None
    while True:
        word = words[pos]
        pos += 1
        negative = word == "-"
        if negative:
            word = words[pos]
            pos += 1

        if word == "(":
            value, pos = _expression(words, pos, params)
        elif word == "x":
            value = "x"
        elif word[0].isdigit():
            # A decimal can abut the following keyword on some runtimes.
            if word[-1] == "f":
                value = int(word[:-2])
                pos -= 1
                words[pos] = "if"
            else:
                value = int(word)
        else:
            value = params[word]
        if negative:
            value = -value

        if product is not None:
            value = ("*", product, value)
        token = words[pos]
        if token == "*":
            product = value
            pos += 1
            continue
        if left is not None:
            value = (sign, left, value)
        if token == ")":
            return value, pos + 1
        if not token:
            return value, pos
        if token == "if":
            op, a, b, c, pos = _condition(words, pos + 1, params)
            other, pos = _expression(words, pos, params)
            return ("if", op, a, b, c, value, other), pos
        left = value
        sign = token
        product = None
        pos += 1


def parse(source, params):
    """Return the stop and expression tree for a valid comprehension."""
    # The final 'for' begins the fixed generator tail. Earlier occurrences
    # can be part of parameter names.
    body = source[source.index("(") + 1:source.rindex("for")]
    body = body.replace("(", " ( ").replace(")", " ) ")
    body = body.replace("+", " + ").replace("-", " - ").replace("*", " * ")
    body = body.replace("<", " <").replace(">", " >")
    words = body.replace("!=", " !=").replace("==", " ==").split()
    words.append("")
    tree, _ = _expression(words, 0, params)
    return params["n"], tree
