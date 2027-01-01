"""Where does a terminal cursor land after a diagnostic stream with tabs, backspaces and double-width glyphs?"""


def initial(seed):
    width = 8 * (5 + seed % 15)
    column = seed // 15 % width
    return width, column, 0, seed + 47, 0


def step(width, column, row, source, wraps):
    source = 16807 * source % 2147483647
    command = source % 64
    if command == 0:
        row += 1
        column = 0
    elif command == 1:
        column = 0
    elif command == 2:
        if column > 0:
            column -= 1
    elif command < 6:
        column = (column // 8 + 1) * 8
    elif command < 15:
        if column == width - 1:
            row += 1
            wraps += 1
            column = 0
        column += 2
    else:
        column += 1
    if column == width:
        column = 0
        row += 1
        wraps += 1
    return width, column, row, source, wraps


def control(state, ticks):
    width, pos, row, source, wraps = state
    lines = 0
    start = wraps
    for _ in range(ticks):
        source = 16807 * source % 2147483647
        op = source & 63
        if op >= 15:
            pos += 1
        elif op >= 6:
            pos += 2
        elif op >= 3:
            pos += 8 - pos % 8
        elif op == 2:
            pos = max(0, pos - 1)
        else:
            if op == 0:
                lines += 1
            pos = 0
        if pos >= width:
            # A glyph that did not fit moves intact to the start of the next line.
            pos = 2 if pos > width else 0
            wraps += 1
    return width, pos, row + lines + wraps - start, source, wraps
