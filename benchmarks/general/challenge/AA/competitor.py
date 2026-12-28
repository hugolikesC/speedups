"""Final values of bounded counters using monotone runs and small palettes."""


def _palette(rows, budget):
    """Prepare a mask-byte delta table only if the entire palette fits."""
    maps = {}
    for bias, scale, _ in rows:
        maps[bias, scale] = None
        if len(maps) > budget:
            return None
    for bias, scale in maps:
        maps[bias, scale] = tuple(bias + (scale * j + 127) // 255 for j in range(256))
    return [(maps[bias, scale], mask) for bias, scale, mask in rows]


def _exposure(cap, requests, rows):
    direction = runs = 0
    fixed = None
    for i in range(len(rows) - 1, -1, -1):
        bias, scale, _ = rows[i]
        if bias >= 0:
            if direction != 1:
                direction, end, need = 1, i + 1, cap
                runs += 1
            need -= bias
        elif bias + scale <= 0:
            if direction != -1:
                direction, end, need = -1, i + 1, cap
                runs += 1
            need += bias + scale
        else:
            # This row has no shared direction. It must be replayed.
            direction, runs = 0, 3
            continue
        if need <= 0:
            fixed = cap if direction == 1 else 0
            if end == len(rows):
                return (fixed,) * len(requests)
            rows = rows[end:]
            break

    out = []
    if fixed is not None and runs == 2:
        # The tail has one direction. Biases can be added once per batch.
        base = fixed
        for bias, _, _ in rows:
            base += bias
        for key, _ in requests:
            x = base
            for _, scale, mask in rows:
                x += (scale * mask[key] + 127) // 255
            out.append(0 if x < 0 else cap if x > cap else x)
        return tuple(out)

    # Require at least three evaluations per lookup-table cell on average.
    budget = len(rows) * len(requests) // (3 * 256)
    palette = _palette(rows, budget) if budget else None
    if palette is not None:
        for key, x in requests:
            if fixed is not None:
                x = fixed
            for delta, mask in palette:
                x += delta[mask[key]]
                if x < 0:
                    x = 0
                elif x > cap:
                    x = cap
            out.append(x)
    else:
        for key, x in requests:
            if fixed is not None:
                x = fixed
            for bias, scale, mask in rows:
                x += bias + (scale * mask[key] + 127) // 255
                if x < 0:
                    x = 0
                elif x > cap:
                    x = cap
            out.append(x)
    return tuple(out)


def _queues(cap, requests, rows):
    # Service in excess of *all* arrivals is guaranteed drain for each ID.
    end = len(rows)
    need = cap
    drained = False
    for i in range(end - 1, -1, -1):
        service, arrivals = rows[i]
        excess = service - len(arrivals)
        if excess < 0:
            end, need = i, cap
        else:
            need -= excess
            if need <= 0:
                if end == len(rows):
                    return (0,) * len(requests)
                rows = rows[end:]
                drained = True
                break

    out = []
    for key, x in requests:
        if drained:
            x = 0
        for service, arrivals in rows:
            x += arrivals.count(key) - service
            if x < 0:
                x = 0
            elif x > cap:
                x = cap
        out.append(x)
    return tuple(out)


def _wrap(cap, requests, rows):
    # The widest panel always moves the least in either direction.
    divisor = -max(requests)[0]
    direction = runs = 0
    fixed = None
    for i in range(len(rows) - 1, -1, -1):
        sign, text = rows[i]
        if sign != direction:
            direction, end, need = sign, i + 1, cap
            runs += 1
        need += len(text) // divisor
        if need <= 0:
            fixed = cap if sign == 1 else 0
            if end == len(rows):
                return (fixed,) * len(requests)
            rows = rows[end:]
            break

    out = []
    if fixed is not None and runs == 2:
        lengths = [len(text) for _, text in rows]
        for width, _ in requests:
            neg = -width
            x = fixed
            for n in lengths:
                x += direction * (n // neg)
            out.append(0 if x < 0 else cap if x > cap else x)
    else:
        for width, x in requests:
            if fixed is not None:
                x = fixed
            neg = -width
            for sign, text in rows:
                x -= sign * (len(text) // neg)
                if x < 0:
                    x = 0
                elif x > cap:
                    x = cap
            out.append(x)
    return tuple(out)


def competitor(payload):
    kind, cap, requests, rows = payload
    if not requests:
        return ()
    if kind == "exposure":
        return _exposure(cap, requests, rows)
    if kind == "queues":
        return _queues(cap, requests, rows)
    return _wrap(cap, requests, rows)
