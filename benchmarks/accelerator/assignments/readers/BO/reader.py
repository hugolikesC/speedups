"""Read guaranteed affine assignment blocks without running their source."""

from struct import Struct


def _expression(words, pos, rows):
    """Return one packed value and the position just after its delimiter."""
    if words[pos + 1] in (",", "|", ")"):
        key = words[pos]
        value = rows.get(key)
        return (int(key) if value is None else value), pos + 2

    total = 0
    factor = 1
    while True:
        key = words[pos]
        pos += 1
        value = rows.get(key)
        if value is None:
            if key == "(":
                value, pos = _expression(words, pos, rows)
            elif key == "-":
                factor = -factor
                continue
            else:
                value = int(key)

        op = words[pos]
        pos += 1
        if op == "*":
            factor *= value
            continue
        total += factor * value
        if op == "+":
            factor = 1
        elif op == "-":
            factor = -1
        elif op in (",", "|", ")"):
            return total, pos
        else:
            raise ValueError("unexpected expression token")


def parse(source, names):
    """Return the integer matrix in names order with a final offset column."""
    d = len(names)
    rows = {name: 1 << (32 * (d - i)) for i, name in enumerate(names)}

    # Spaces around punctuation preserve token boundaries even for x-=-2.
    # The vertical bar is outside the grammar and marks a line boundary.
    words = (source.replace("\n", " | ").replace("=", " = ")
             .replace(",", " , ").replace("(", " ( ").replace(")", " ) ")
             .replace("*", " * ").replace("+", " + ").replace("-", " - ")
             .split())
    if words[-1] != "|":
        words.append("|")
    pos = 0
    while pos < len(words):
        target = words[pos]
        op = words[pos + 1]
        if op == ",":
            equal = words.index("=", pos + 3)
            targets = range(pos, equal, 2)
            pos = equal + 1
            pending = {}
            for j in targets:
                value, pos = _expression(words, pos, rows)
                pending[words[j]] = value
            rows.update(pending)
        elif op == "=":
            rows[target], pos = _expression(words, pos + 2, rows)
        else:
            value, pos = _expression(words, pos + 3, rows)
            if op == "+":
                rows[target] += value
            elif op == "-":
                rows[target] -= value
            elif op == "*":
                rows[target] *= value
            else:
                raise ValueError("unexpected assignment token")

    # Adding half a radix to each signed digit prevents borrowed bits from
    # crossing columns. Flipping those high bits yields signed 32-bit words.
    layout = Struct(f">{d + 1}i")
    bias = int.from_bytes(b"\x80\0\0\0" * (d + 1), "big")
    return tuple(layout.unpack(((row + bias) ^ bias).to_bytes(layout.size, "big"))
                 for row in rows.values())
