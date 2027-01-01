"""Read guaranteed-valid integer range sums without evaluating them."""


def _tree(text, scope):
    # The first segment is sum(EXPR). A frame holds an additive left
    # operand, its operator and any pending left operand of a product.
    pos = 4
    frames = []
    left = sign = product = None
    while True:
        while text[pos] == "(":
            frames.append((left, sign, product))
            left = product = None
            pos += 1

        # All token continuations sort at or above '0'. All delimiters
        # sort below it. The first character can include a literal's sign.
        end = pos + 1
        while text[end] >= "0":
            end += 1
        token = text[pos:end]
        node = scope.get(token)
        if node is None:
            node = int(token)

        while True:
            if product is not None:
                node = ("*", product, node)
            op = text[end]
            end += 1
            if op == "*":
                product = node
                break
            product = None
            if left is not None:
                node = (sign, left, node)
            if op != ")":
                left, sign = node, op
                break
            if not frames:
                return node
            left, sign, product = frames.pop()
        pos = end


def read(source, params):
    # Mark the mandatory keyword boundaries before removing spaces.
    # The inserted ')' gives every range segment the same two closers.
    parts = source.replace(" for ", ")|").replace(" ", "").split("|")
    scope = params.copy()
    bounds = []
    for width in range(1, len(parts)):
        name, _, stop = parts[width].partition("inrange(")
        stop = stop[:-2]
        if width == 1 and "+" not in stop:
            offset = scope.get(stop)
            bounds.append((int(stop) if offset is None else offset,))
        else:
            row = [0] * width
            for term in stop.split("+"):
                value = scope.get(term)
                if value is None:
                    if "*" in term:
                        factor, _, index = term.partition("*")
                        row[scope[index][1] + 1] += int(factor)
                    else:
                        row[0] += int(term)
                elif type(value) is int:
                    row[0] += value
                else:
                    row[value[1] + 1] += 1
            bounds.append(tuple(row))
        scope[name] = ("var", width - 1)
    return tuple(bounds), _tree(parts[0], scope)
