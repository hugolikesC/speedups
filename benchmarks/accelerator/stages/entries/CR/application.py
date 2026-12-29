"""Fit text columns and line boxes into a print section."""


def label():
    return "Print section column widths and line capacity"


def make(seed, n, k):
    if not n:
        return ()
    papers = ((432, 648), (504, 720), (595, 842), (612, 792))
    columns = ((1, 0), (2, 12), (2, 18), (3, 12))
    margins = (36, 45, 54, 63)
    pitches = (11, 12, 14, 16)
    styles = []
    for residue in range(k):
        # An odd stride traverses all seven base-four choices without repeats.
        code = (4051 * seed + 10127 * residue) % (4 ** 7)
        code, paper = divmod(code, 4)
        code, layout = divmod(code, 4)
        code, top = divmod(code, 4)
        code, inner = divmod(code, 4)
        code, pitch = divmod(code, 4)
        bottom, outer = divmod(code, 4)
        width, height = papers[paper]
        count, gap = columns[layout]
        styles.append(b'%d %d %d %d %02d|%d %d %d %d' % (
            width, margins[inner], margins[outer], count, gap,
            height, margins[top], margins[bottom], pitches[pitch]))
    return tuple(b'%010d.%04d|' % (seed, i + 1) + styles[i % k] for i in range(n))


def prepare(item):
    # The print queue prefixes each section with a 16-byte job and section tag.
    return item[16:].decode('ascii')


def _columns(fields):
    width, inner, outer, count, gap = map(int, fields.split())
    body = width - inner - outer
    if count == 1:
        return f'1 column {body} pt wide. '
    span = (body - (count - 1) * gap) / count
    return f'{count} columns {span:.1f} pt wide, {gap} pt apart. '


def _lines(fields):
    height, top, bottom, pitch = map(int, fields.split())
    lines, spare = divmod(height - top - bottom, pitch)
    return f'{lines} lines per column at {pitch} pt, {spare} pt spare.'


def finish(value):
    horizontal, vertical = value.split('|')
    return _columns(horizontal) + _lines(vertical)


def fast(items):
    descriptions = {}
    widths = {}
    depths = {}
    lookup = descriptions.get
    result = []
    append = result.append
    for item in items:
        spec = item[16:]
        text = lookup(spec)
        if text is None:
            horizontal, _, vertical = spec.partition(b'|')
            across = widths.get(horizontal)
            if across is None:
                widths[horizontal] = across = _columns(horizontal)
            down = depths.get(vertical)
            if down is None:
                depths[vertical] = down = _lines(vertical)
            descriptions[spec] = text = across + down
        append(text)
    return tuple(result)
