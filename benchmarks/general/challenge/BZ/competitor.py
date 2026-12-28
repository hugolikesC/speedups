"""Maintain complete immutable views using the structure of each operation."""


def _order(n, initial, batches):
    cells = list(initial)
    bands, rates = 2 * n, 3 * n
    # Each bucket stores row -> undiscounted subtotal, including zero rows.
    groups = [{} for _ in range(len(cells) - rates)]
    totals = [0] * n
    for i in range(n):
        band = cells[bands + i]
        gross = cells[i] * cells[n + i]
        groups[band][i] = gross
        totals[i] = (gross * (10000 - cells[rates + band]) + 5000) // 10000

    frames = [tuple(totals)]
    for batch in batches:
        if not batch:
            frames.append(frames[-1])
            continue
        # Only final writes matter. Visit each repriced group at most once.
        writes = dict(batch).items() if len(batch) > 1 else batch
        for k, value in writes:
            old = cells[k]
            if value == old:
                continue
            cells[k] = value
            if k >= rates:
                factor = 10000 - value
                for i, gross in groups[k - rates].items():
                    totals[i] = (gross * factor + 5000) // 10000
            else:
                i = k % n
                if k >= bands:
                    del groups[old][i]
                band = cells[bands + i]
                gross = cells[i] * cells[n + i]
                groups[band][i] = gross
                totals[i] = (gross * (10000 - cells[rates + band]) + 5000) // 10000
        frames.append(tuple(totals))
    return tuple(frames)


def _layers(n, initial, batches):
    cells = list(initial)
    base = 2 * n
    pixels = [b if a == 0 else f if a == 255 else b + (a * (f - b) + 127) // 255
              for a, f, b in zip(initial[:n], initial[n:base], initial[base:])]
    frames = [tuple(pixels)]
    for batch in batches:
        if not batch:
            frames.append(frames[-1])
            continue
        for k, value in batch:
            cells[k] = value
            i = k % n
            a = cells[i]
            if a == 0:
                pixels[i] = cells[base + i]
            elif a == 255:
                pixels[i] = cells[n + i]
            else:
                b = cells[base + i]
                pixels[i] = b + (a * (cells[n + i] - b) + 127) // 255
        frames.append(tuple(pixels))
    return tuple(frames)


def _general(links, pred, batch):
    changed = set()
    for tail, target in batch:
        old = links[tail]
        if old != target:
            pred[old].remove(tail)
            pred[target].add(tail)
            links[tail] = target
            changed.add(tail)
    # Only the first two predecessor levels can read a changed link.
    parents = {p for v in changed for p in pred[v]} - changed
    changed.update(parents)
    for p in parents:
        changed.update(pred[p])
    return changed


def _shuttle(n, initial, batches):
    links = list(initial)
    inverse = [None] * n
    for i, j in enumerate(links):
        inverse[j] = i
    if None in inverse:
        inverse = None
    pred = None
    signs = [(a, links[a], links[links[a]]) for a in links]
    frames = [tuple(signs)]
    for batch in batches:
        if not batch:
            frames.append(frames[-1])
            continue
        # A swap on a permutation preserves its single predecessor per stop.
        todo = None
        if inverse is not None and len(batch) == 2:
            (u, y), (v, x) = batch
            if u != v and links[u] == x and links[v] == y:
                links[u], links[v] = y, x
                inverse[y], inverse[x] = u, v
                a, b = inverse[u], inverse[v]
                todo = (u, v, a, b, inverse[a], inverse[b])
        if todo is None:
            if pred is None:
                pred = [set() for _ in links]
                for i, j in enumerate(links):
                    pred[j].add(i)
                inverse = None
            todo = _general(links, pred, batch)
        for i in todo:
            a = links[i]
            b = links[a]
            signs[i] = a, b, links[b]
        frames.append(tuple(signs))
    return tuple(frames)


def competitor(payload):
    tag, n, initial, batches = payload
    if tag == "order":
        return _order(n, initial, batches)
    if tag == "layers":
        return _layers(n, initial, batches)
    if tag == "shuttle":
        return _shuttle(n, initial, batches)
    raise ValueError(tag)
