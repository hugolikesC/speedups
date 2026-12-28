"""Maintain full immutable views by sharing the work of dependent rows."""

from struct import Struct


def _projection(groups, n):
    """Compile a rate-only projection for stable, bounded subtotals."""
    # Limit both the number of long integers and their combined size.
    if not groups or len(groups) > min(24, n // 4):
        return None
    largest = 0
    for rows in groups.values():
        if min(rows.values()) < 0:
            return None
        largest = max(largest, max(rows.values()))
    if largest >= 1 << 32:
        return None

    # Q = 2**shift exceeds every subtotal times 10000. Each lane
    # reserves fractional bytes followed by four whole-number bytes.
    skip = (largest.bit_length() + 14 + 7) // 8
    shift = 8 * skip
    stride = skip + 4
    size = stride * n
    put = Struct("<I").pack_into
    columns = []
    for band, rows in groups.items():
        buf = bytearray(size)
        for i, gross in rows.items():
            put(buf, stride * i, gross)
        columns.append((3 * n + band, int.from_bytes(buf, "little")))
    half = (1 << (shift - 1)).to_bytes(stride, "little")
    bias = int.from_bytes(half * n, "little")
    unpack = Struct("<" + (str(skip) + "xI") * n).unpack

    def project(cells):
        acc = bias
        for key, column in columns:
            factor = 10000 - cells[key]
            if not 0 <= factor <= 10000:
                return None
            weight = ((factor << shift) + 9999) // 10000
            acc += column * weight
        return unpack(acc.to_bytes(size, "little"))

    return project


def _order(n, initial, batches):
    band0, rate0 = 2 * n, 3 * n
    cells = list(initial)
    groups = {}
    amounts = [0] * n
    for i in range(n):
        gross = cells[i] * cells[n + i]
        if gross:
            band = cells[band0 + i]
            groups.setdefault(band, {})[i] = gross
            amounts[i] = (gross * (10000 - cells[rate0 + band]) + 5000) // 10000
    frames = [tuple(amounts)]
    project = None
    work = 0
    for batch in batches:
        if not batch:
            frames.append(frames[-1])
            continue
        # Detach a changed line once, before changing its band. Reinsert
        # after updating rates so it is priced once at its final values.
        lines = set()
        rates = []
        fanout = 0
        writes = batch if len(batch) == 1 else dict(batch).items()
        for key, value in writes:
            if cells[key] == value:
                continue
            if key >= rate0:
                band = key - rate0
                bucket = groups.get(band)
                if bucket:
                    rates.append(band)
                    fanout += len(bucket)
            else:
                i = key % n
                if i not in lines:
                    lines.add(i)
                    band = cells[band0 + i]
                    bucket = groups.get(band)
                    if bucket is not None:
                        bucket.pop(i, None)
                        if not bucket:
                            del groups[band]
            cells[key] = value

        if lines:
            project = None
            work = 0
        else:
            if not fanout:
                frames.append(frames[-1])
                continue
            if fanout * 2 >= n:
                if project is None and work is not None:
                    work += fanout
                    if work >= 2 * n:
                        project = _projection(groups, n)
                        work = None
                if project is not None:
                    frame = project(cells)
                    if frame is not None:
                        frames.append(frame)
                        amounts = None
                        continue

        if amounts is None:
            amounts = list(frames[-1])
        visible = False
        for band in rates:
            bucket = groups.get(band)
            if bucket:
                visible = True
                factor = 10000 - cells[rate0 + band]
                for i, gross in bucket.items():
                    amounts[i] = (gross * factor + 5000) // 10000
        for i in lines:
            gross = cells[i] * cells[n + i]
            band = cells[band0 + i]
            if gross:
                groups.setdefault(band, {})[i] = gross
            amount = (gross * (10000 - cells[rate0 + band]) + 5000) // 10000
            if amount != amounts[i]:
                visible = True
                amounts[i] = amount
        frames.append(tuple(amounts) if visible else frames[-1])
    return tuple(frames)


def _layers(n, initial, batches):
    alpha = list(initial[:n])
    front = list(initial[n:2*n])
    back = list(initial[2*n:])
    pixels = [b if not a else f if a == 255 else b + (a * (f - b) + 127) // 255
              for a, f, b in zip(alpha, front, back)]
    frames = [tuple(pixels)]
    back0 = 2 * n
    for batch in batches:
        changed = False
        writes = dict(batch).items() if len(batch) > n else batch
        for key, value in writes:
            if key < n:
                i = key
                if alpha[i] == value:
                    continue
                alpha[i] = a = value
            elif key < back0:
                i = key - n
                front[i] = value
                a = alpha[i]
                if not a:
                    continue
            else:
                i = key - back0
                back[i] = value
                a = alpha[i]
                if a == 255:
                    continue
            b = back[i]
            out = b if not a else front[i] if a == 255 else b + (a * (front[i] - b) + 127) // 255
            if out != pixels[i]:
                pixels[i] = out
                changed = True
        frames.append(tuple(pixels) if changed else frames[-1])
    return tuple(frames)


def _shuttle(n, initial, batches):
    links = list(initial)
    inverse = [None] * n
    for i, v in enumerate(links):
        inverse[v] = i
    permutation = None not in inverse
    # One triple per first destination, shared by all signs that use it.
    if permutation:
        signs = [(v, (w := links[v]), links[w]) for v in links]
    else:
        route = [None if inverse[v] is None else (v, w, links[w])
                 for v, w in enumerate(links)]
        signs = [route[v] for v in links]
    frames = [tuple(signs)]
    pred = None
    for batch in batches:
        if not batch:
            frames.append(frames[-1])
            continue
        if permutation and len(batch) == 2:
            (u, y), (v, x) = batch
            if u != v and links[u] == x and links[v] == y:
                links[u], links[v] = y, x
                inverse[y], inverse[x] = u, v
                # Move the two references first. Then only four destination
                # triples may need repair, including on short cycles.
                signs[u], signs[v] = signs[v], signs[u]
                a, b = inverse[u], inverse[v]
                signs[a] = (u, y, links[y])
                signs[b] = (v, x, links[x])
                signs[inverse[a]] = (a, u, y)
                signs[inverse[b]] = (b, v, x)
                frames.append(tuple(signs))
                continue

        writes = dict(batch)
        changed = {i for i, v in writes.items() if links[i] != v}
        if not changed:
            frames.append(frames[-1])
            continue
        if pred is None:
            pred = [set() for _ in links]
            route = [None] * n
            for i, v in enumerate(links):
                pred[v].add(i)
                # Swaps update signs directly. Restore the shared table.
                route[v] = signs[i]
            permutation = False
        affected = changed.copy()
        for i in changed:
            old = links[i]
            pred[old].remove(i)
            if not pred[old]:
                route[old] = None
            links[i] = v = writes[i]
            if not pred[v]:
                affected.add(v)
            pred[v].add(i)
        for v in changed:
            for parent in pred[v]:
                if pred[parent]:
                    affected.add(parent)
        for v in affected:
            if not pred[v]:
                continue
            w = links[v]
            row = route[v] = (v, w, links[w])
            for i in pred[v]:
                signs[i] = row
        for i in changed:
            signs[i] = route[links[i]]
        frames.append(tuple(signs))
    return tuple(frames)


def improved(payload):
    tag, n, initial, batches = payload
    if tag == "order":
        return _order(n, initial, batches)
    if tag == "layers":
        return _layers(n, initial, batches)
    if tag == "shuttle":
        return _shuttle(n, initial, batches)
    raise ValueError(tag)
