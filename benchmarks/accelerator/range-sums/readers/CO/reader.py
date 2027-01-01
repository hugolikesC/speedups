"""Read a valid integer range sum without importing a parser."""


def _tree(body, names):
    atom = names.get(body)
    if atom is not None:
        return atom

    words = (body.replace("(", " ( ").replace(")", " ) ")
             .replace("+", " + ").replace("-", " - ").replace("*", " * "))
    tokens = iter(words.split())
    groups = []
    left = sign = product = None
    # Each iteration begins at an operand, so a leading minus signs a literal.
    for word in tokens:
        if word == "(":
            groups.append((left, sign, product))
            left = product = None
            continue
        if word == "-":
            node = -int(next(tokens))
        elif word[0] <= "9":
            node = int(word)
        else:
            node = names[word]

        while True:
            if product is not None:
                node = ("*", product, node)
            op = next(tokens, None)
            if op == "*":
                product = node
                break
            if left is not None:
                node = (sign, left, node)
            if op == ")":
                # The completed group is one operand in its parent.
                left, sign, product = groups.pop()
                continue
            if op is None:
                return node
            left, sign, product = node, op, None
            break
    raise ValueError("missing operand")


def read(source, params):
    """Return bound rows and the unsimplified tree for a guaranteed valid sum."""
    head, *clauses = source.split(" for ")
    names = params.copy()
    rows = []
    for i, clause in enumerate(clauses):
        header, _, rest = clause.partition("(")
        name = header.split()[0]
        stop = rest.partition(")")[0].replace(" ", "")
        row = [0] * (i + 1)
        for term in stop.split("+"):
            if term[0] <= "9":
                if "*" in term:
                    scale, index = term.split("*")
                    row[names[index][1] + 1] += int(scale)
                else:
                    row[0] += int(term)
            else:
                item = names[term]
                if type(item) is int:
                    row[0] += item
                else:
                    row[item[1] + 1] += 1
        rows.append(tuple(row))
        names[name] = ("var", i)
    return tuple(rows), _tree(head.partition("(")[2].strip(), names)
