"""Count catalogue lines by tracking unused cells.

A label can join the current line if its width is strictly less than
the remaining space. The separator needs the extra cell. Starting with
no free space opens the first line on demand. Filling each line as far
as possible leaves the shortest suffix, and removing labels from the
front of a suffix cannot increase the number of lines it needs.
"""


def total(widths, columns):
    lines = 0
    free = 0
    for width in widths:
        if width < free:
            free -= width + 1
        else:
            lines += 1
            free = columns - width
    return lines
