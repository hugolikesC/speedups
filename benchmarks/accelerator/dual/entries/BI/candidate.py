"""Ordered two-stage map with small per-block indexes of output positions."""


def _block(prepare, finish, items, out, start, end):
    x0 = items[start]
    y0 = prepare(x0)
    first = finish(y0)
    out.append(first)
    source = type(x0)
    middle = type(y0)
    if source is not int and source is not str and source is not bytes:
        source = None
    if middle is not int and middle is not str and middle is not bytes:
        middle = None

    # A very short batch uses the completed first pair as its only entry.
    if end - start <= 8:
        for i in range(start + 1, end):
            x = items[i]
            if type(x) is source and x == x0:
                out.append(first)
                continue
            y = prepare(x)
            out.append(first if type(y) is middle and y == y0 else finish(y))
        return

    inputs = {x0: start} if source is not None else {}
    prepared = {y0: start} if middle is not None else {}
    input_hit = middle_hit = False
    cut = min(end, start + max(32, (end - start) // 8))

    # The index inserted on a miss is also the eventual output position.
    for i in range(start + 1, cut):
        x = items[i]
        if type(x) is source:
            p = inputs.setdefault(x, i)
            if p != i:
                input_hit = True
                out.append(out[p])
                continue
        y = prepare(x)
        if type(y) is middle:
            p = prepared.setdefault(y, i)
            if p != i:
                middle_hit = True
                out.append(out[p])
                continue
        out.append(finish(y))

    if cut == end:
        return
    if not input_hit:
        inputs.clear()
        if not middle_hit:
            prepared.clear()
            out.extend(map(finish, map(prepare, items[cut:end])))
            if len(out) != end:  # map stops silently on a callback StopIteration
                raise RuntimeError("callback raised StopIteration")
            return

        # Unique sources can still yield the same prepared value.
        for i in range(cut, end):
            y = prepare(items[i])
            p = prepared.setdefault(y, i) if type(y) is middle else i
            out.append(finish(y) if p == i else out[p])
        return

    if not middle_hit:
        prepared.clear()
    for i in range(cut, end):
        x = items[i]
        if type(x) is source:
            p = inputs.setdefault(x, i)
            if p != i:
                out.append(out[p])
                continue
        y = prepare(x)
        p = prepared.setdefault(y, i) if middle_hit and type(y) is middle else i
        out.append(finish(y) if p == i else out[p])


def run(prepare, finish, items):
    n = len(items)
    try:
        if n == 0:
            return ()
        if n == 1:
            return (finish(prepare(items[0])),)
        out = []
        if n <= 4096:
            _block(prepare, finish, items, out, 0, n)
        else:
            for start in range(0, n, 4096):
                _block(prepare, finish, items, out, start, min(start + 4096, n))
        return tuple(out)
    except StopIteration as error:
        raise RuntimeError("callback raised StopIteration") from error
