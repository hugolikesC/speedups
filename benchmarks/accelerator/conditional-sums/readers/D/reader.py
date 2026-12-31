"""Read one conditional sum from the fixed, valid input grammar."""


def _choice(tokens, params, yes):
    # The reversed stack starts with the predicate. In an ungrouped
    # predicate the coefficient names occupy positions 1, 7 and 11.
    # A two-character comparison has a separate trailing equals token.
    if len(tokens) >= 15 and (tokens[-14] == "else" or tokens[-15] == "else"):
        a, b, c = params[tokens[-1]], params[tokens[-7]], params[tokens[-11]]
        op = tokens[-12]
        if tokens[-13] == "=":
            op += "="
            del tokens[-15:]
        else:
            del tokens[-14:]
    else:
        # Grouping may surround any part of the fixed polynomial.
        names = []
        op = ""
        while True:
            word = tokens.pop()
            if word == "else" or word == "0else":
                break
            if word in ("<", ">", "!", "="):
                op += word
            elif word != "x" and word[0].isalpha():
                names.append(params[word])
        a, b, c = names
    return ("if", op, a, b, c, yes, _read(tokens, params, 0))


def _read(tokens, params, rank):
    # Rank zero accepts the whole expression. Rank one consumes only
    # products after a sum operator. Rank two takes just one factor.
    word = tokens.pop()
    if word == "x":
        left = "x"
    elif word == "(":
        left = _read(tokens, params, 0)
        if tokens:
            tokens.pop()
    elif word == "-":
        # Only decimal literals can carry a unary sign.
        left = -_read(tokens, params, 2)
    elif word[0].isdigit():
        if word.endswith("if"):
            tokens.append("if")
            word = word[:-2]
        left = int(word)
    else:
        left = params[word]

    while tokens:
        op = tokens[-1]
        if op == "*" and rank < 2:
            tokens.pop()
            left = ("*", left, _read(tokens, params, 2))
        elif rank == 0 and op in ("+", "-"):
            tokens.pop()
            left = (op, left, _read(tokens, params, 1))
        elif rank == 0 and op == "if":
            tokens.pop()
            return _choice(tokens, params, left)
        else:
            break
    return left


def parse(source, params):
    """Return the stop and the unsimplified tree for a valid sum."""
    # No occurrence of "for" can follow the loop keyword in this wrapper.
    start = source.index("(", source.index("sum")) + 1
    body = source[start:source.rindex("for")]
    tokens = (
        body.replace("(", " ( ").replace(")", " ) ")
        .replace("+", " + ").replace("-", " - ").replace("*", " * ")
        .replace("<", " < ").replace(">", " > ").replace("!", " ! ").replace("=", " = ")
        .split()
    )
    tokens.reverse()
    return params["n"], _read(tokens, params, 0)
