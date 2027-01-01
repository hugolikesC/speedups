"""How many columns does the widest byte-oriented text row occupy after expanding tabs and breaking at CR or LF?"""


def solve(data, seed):
    tab = 2 + seed % 7
    column = 0
    widest = 0
    for x in data:
        if x == 10 or x == 13:
            if column > widest:
                widest = column
            column = 0
        elif x == 9:
            column += tab - column % tab
        else:
            column += 1
    widest = column if column > widest else widest
    return widest


def control(data, seed):
    width = 2 + seed % 7
    expanded = data.expandtabs(width) if b"\t" in data else data
    return max(map(len, expanded.splitlines()), default=0)
