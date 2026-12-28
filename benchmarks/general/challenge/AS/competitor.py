"""Project rows into two flat columns and update those columns on writes."""


def _words(line):
    return len(line.split())


def _letters(line):
    return len(line) - line.count(32)


def competitor(payload):
    kind, source, requests = payload
    if kind == "copy":
        functions = _words, _letters
    elif kind == "levels":
        functions = min, max
    elif kind == "bitmap":
        functions = int.bit_count, int.bit_length
    else:
        raise ValueError(kind)

    first, second = functions
    n = len(source)
    columns = [None, None]
    answers = []
    for mode, edits, lo, hi in requests:
        for start, patch in edits:
            size = len(patch)
            if size == n:
                # A complete frame replaces all earlier rows and both views.
                source = patch
                columns = [None, None]
                continue
            if not size:
                continue

            # Keep a row directory only while another column can still open.
            stop = start + size
            if source is not None:
                if type(source) is tuple:
                    source = list(source)
                source[start:stop] = patch

            a, b = columns
            # The immutable version might itself be an earlier full reply.
            if type(a) is bytes:
                a = columns[0] = memoryview(bytearray(a))
            if type(b) is bytes:
                b = columns[1] = memoryview(bytearray(b))

            if size == 1:
                row = patch[0]
                if a is not None:
                    a[start] = first(row)
                if b is not None:
                    b[start] = second(row)
            elif source is None and size <= 8:
                for i, row in enumerate(patch, start):
                    a[i] = first(row)
                    b[i] = second(row)
            else:
                if a is not None:
                    a[start:stop] = bytes(map(first, patch))
                if b is not None:
                    b[start:stop] = bytes(map(second, patch))

        if lo == hi:
            answers.append(b'')
            continue
        column = columns[mode]
        if column is None:
            # Keep isolated, narrow lookups proportional to the window.
            if (hi - lo) * 8 < n:
                answers.append(bytes(map(functions[mode], source[lo:hi])))
                continue
            column = columns[mode] = bytes(map(functions[mode], source))
            if columns[1 - mode] is not None:
                source = None
        answers.append(bytes(column[lo:hi]))
    return tuple(answers)
