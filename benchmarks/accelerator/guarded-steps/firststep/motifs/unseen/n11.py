"""Find the widest line and final cursor column on a tabbed fixed-pitch terminal."""


def solve(data, seed):
    stop = 2 + seed % 7
    column = 0
    widest = 0
    for x in data:
        if x == 9:
            column += stop - column % stop
        elif x == 10 or x == 13:
            column = 0
        else:
            column += 1
        if column > widest:
            widest = column
    return widest, column


def control(data, seed):
    expanded = data.expandtabs(2 + seed % 7)
    lines = expanded.replace(b"\r", b"\n").split(b"\n")
    return max(map(len, lines)), len(lines[-1])
