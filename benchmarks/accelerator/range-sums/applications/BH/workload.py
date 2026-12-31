"""Total raggedness of three-line wraps for a growing list of stock codes."""


def generate(seed, n):
    """Choose a fixed character pitch per code and a first-line label width."""
    settings, width = divmod(seed, 8)
    _, label = divmod(settings, 10)
    pitch = 5 + width
    lead = 4 + label

    # Each index is the inclusive endpoint of one nonempty line.
    end = ("var", 0)
    second = ("var", 1)
    first = ("var", 2)
    # One trailing space is absent from every line, so it cancels in each gap.
    gap12 = ("+", lead, ("*", pitch, ("-", ("+", ("*", 2, first), 1), second)))
    gap23 = ("*", pitch, ("-", ("-", ("*", 2, second), first), end))
    cost = ("+", ("*", gap12, gap12), ("*", gap23, gap23))
    return ((n,), (0, 1), (0, 0, 1)), cost


def direct(bounds, expr):
    """Move the first break one code at a time, scoring every candidate wrap."""
    gap12 = expr[1][1]
    lead, pitch = gap12[1], gap12[2][1]
    twice = 2 * pitch
    total = 0
    for end in range(bounds[0][0]):
        for second in range(end):
            # Initially the first line contains a single code.
            left = lead + (1 - second) * pitch
            right = (2 * second - end) * pitch
            for first in range(second):
                total += left * left + right * right
                # Moving one code from line two to line one affects both gaps.
                left += twice
                right -= pitch
    return total
