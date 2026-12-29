"""Show the spreadsheet cell containing each drawing anchor."""

_MASK = 0x3FFF


def label():
    return "A1 cell labels for spreadsheet drawing anchors"


def make(seed, n, k):
    """Place anchors in the first k cells of a 128-column by 64-row window."""
    if n == 0:
        return ()
    phase, window = divmod(seed - 1, 1 << 21)
    top, left = divmod((541 * window) % (1 << 21), 128)
    anchors = []
    for i in range(n):
        dy, dx = divmod(i % k, 128)
        row = 64 * top + dy
        column = 128 * left + dx
        # Two seven-bit offsets locate the point within this cell.
        point = (phase + 173 * i) & _MASK
        anchors.append((row << 28) | (column << 14) | point)
    return tuple(anchors)


def prepare(item):
    """Return the one-based R1C1 address used in the layout export."""
    row = (item >> 28) + 1
    column = ((item >> 14) & _MASK) + 1
    return b"R%dC%d" % (row, column)


def finish(value):
    """Turn an exported address into the A1 label shown by the drawing tool."""
    row, column = value[1:].split(b"C")
    number = int(column)
    letters = ""
    while number:
        number, digit = divmod(number - 1, 26)
        letters = chr(65 + digit) + letters
    return letters + row.decode("ascii")


def _column(index):
    # A 14-bit zero-based column has at most three letters.
    prefix, last = divmod(index, 26)
    end = chr(65 + last)
    if prefix == 0:
        return end
    first, middle = divmod(prefix - 1, 26)
    end = chr(65 + middle) + end
    return chr(64 + first) + end if first else end


def fast(items):
    """Generate the display labels directly from the packed cell addresses."""
    labels = {}
    columns = {}
    rows = {}
    result = []
    for item in items:
        cell = item >> 14
        text = labels.get(cell)
        if text is None:
            x = cell & _MASK
            letters = columns.get(x)
            if letters is None:
                columns[x] = letters = _column(x)
            y = cell >> 14
            digits = rows.get(y)
            if digits is None:
                rows[y] = digits = str(y + 1)
            labels[cell] = text = letters + digits
        result.append(text)
    return tuple(result)
