"""Find the first line with adjacent equal words in an ASCII cue sheet.

Lowercase a block at a time, ending only at a line feed so a pair cannot
be split. Repeated instructions have the same verdict. For large blocks,
dictionary keys give the distinct lines in first-occurrence order. The
first matching key therefore identifies the earliest bad line. Look up its
original position only once, keeping blank and repeated lines in the count.
"""


def total(text):
    first_line = 1
    start = 0
    size = len(text)
    while start < size:
        stop = text.find("\n", start + 128 * 1024)
        if stop < 0:
            stop = size
        lines = text[start:stop].lower().split("\n")
        # Skip the cost of building a dictionary for short lists.
        candidates = lines if len(lines) < 128 else dict.fromkeys(lines)
        for line in candidates:
            previous = None
            for word in line.split():
                if word == previous:
                    return first_line + lines.index(line)
                previous = word
        first_line += len(lines)
        start = stop + 1
    return -1
