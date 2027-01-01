"""How many commas and line feeds fall outside double quotes in a table export with doubled quote escapes?"""


def solve(data, seed):
    quoted = 0
    commas = 0
    lines = 0
    for x in data:
        if x == 34:
            quoted = 1 - quoted
        elif quoted == 0:
            if x == 44:
                commas += 1
            elif x == 10:
                lines += 1
    return commas, lines, quoted


def control(data, seed):
    if b'"' not in data:
        return data.count(b","), data.count(b"\n"), 0
    # Limit split and join scratch space even on runs of repeated quotes.
    quoted = commas = lines = 0
    for offset in range(0, len(data), 65536):
        fragments = data[offset:offset + 65536].split(b'"')
        outside = b"".join(fragments[quoted::2])
        commas += outside.count(b",")
        lines += outside.count(b"\n")
        quoted = (quoted + len(fragments) - 1) % 2
    return commas, lines, quoted
