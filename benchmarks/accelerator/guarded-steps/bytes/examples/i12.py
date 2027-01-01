"""What are the unmatched opening and closing parentheses and peak nesting depth when backslashes escape the next byte?"""


def solve(data, seed):
    depth = 0
    peak = 0
    unmatched = 0
    escaped = 0
    for x in data:
        if escaped == 1:
            escaped = 0
        elif x == 92:
            escaped = 1
        elif x == 40:
            depth += 1
            if depth > peak:
                peak = depth
        elif x == 41:
            if depth == 0:
                unmatched += 1
            else:
                depth -= 1
    return depth, unmatched, peak


def control(data, seed):
    import re
    level = low = high = 0
    for token in re.finditer(rb"\\.|[()]", data, re.DOTALL):
        if token[0] == b"(":
            level += 1
            if level - low > high:
                high = level - low
        elif token[0] == b")":
            level -= 1
            if level < low:
                low = level
    return level - low, -low, high
