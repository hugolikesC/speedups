"""Read a valid conditional range sum directly into its immutable tuple tree."""


class _Reader:
    __slots__ = ("text", "values", "end")

    def __init__(self, text, values):
        self.text = text
        self.values = values

    def coefficient(self, i):
        text = self.text
        while text[i] in " \t\f(":
            i += 1
        j = i + 1
        while text[j].isalnum() or text[j] == "_":
            j += 1
        self.end = j
        return self.values[text[i:j]]

    def expression(self, i, rank):
        text = self.text
        while text[i] in " \t\f":
            i += 1

        if text[i] == "(":
            left = self.expression(i + 1, 0)
            i = self.end + 1
        elif text[i] == "-":
            # Only a decimal literal can be negated. Bind just the atom.
            left = -self.expression(i + 1, 2)
            i = self.end
        elif text[i].isdigit():
            j = i + 1
            while text[j].isdigit() or text[j] == "_":
                j += 1
            left = int(text[i:j])
            i = j
        else:
            j = i + 1
            while text[j].isalnum() or text[j] == "_":
                j += 1
            name = text[i:j]
            left = "x" if name == "x" else self.values[name]
            i = j

        # An equal-rank arithmetic operator belongs to the caller, giving
        # left association. Parentheses and false branches reset the rank.
        while True:
            while text[i] in " \t\f":
                i += 1
            op = text[i]
            if op == "*" and rank < 2:
                right = self.expression(i + 1, 2)
            elif op in "+-" and rank < 1:
                right = self.expression(i + 1, 1)
            elif op == "i" and rank == 0:
                # The fixed test has exactly two pluses. Search for else
                # only past the final name, which could itself contain else.
                a = self.coefficient(i + 2)
                b = self.coefficient(text.index("+", self.end) + 1)
                c = self.coefficient(text.index("+", self.end) + 1)
                j = self.end
                while text[j] in " \t\f)":
                    j += 1
                comparison = text[j:j + 1 + (text[j + 1] == "=")]
                other = self.expression(text.index("else", j) + 4, 0)
                return ("if", comparison, a, b, c, left, other)
            else:
                self.end = i
                return left
            left = (op, left, right)
            i = self.end


def parse(source, params):
    """Read the expression up to the guaranteed comprehension clause."""
    reader = _Reader(source, params)
    start = source.index("(", source.index("sum") + 3) + 1
    return params["n"], reader.expression(start, 0)
