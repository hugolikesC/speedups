"""Exact repeat jumps over byte streams with state, a total and ordered output."""

from random import Random


def _relay(state, data):
    level, active = state
    ticks = 0
    edges = bytearray()
    for sample in data:
        if sample:
            if level < 5:
                level += 1
                if level == 5 and not active:
                    active = True
                    edges.append(43)
        elif level:
            level -= 1
            if not level and active:
                active = False
                edges.append(45)
        ticks += active
    return (level, active), ticks, bytes(edges)


def _pack(used, data):
    fills = bytearray()
    for weight in data:
        if used + weight > 32:
            fills.append(used)
            used = weight
        else:
            used += weight
    return used, 32 * len(fills) - sum(fills), bytes(fills)


def _raster(carry, data):
    dots = bytearray()
    for shade in data:
        carry += shade
        dots.append(carry >> 8)
        carry &= 255
    return carry, dots.count(1), bytes(dots)


def _kernel(kind):
    if kind == 'relay':
        return _relay
    if kind == 'pack':
        return _pack
    if kind == 'raster':
        return _raster
    raise ValueError(kind)


def direct(payload):
    kind, state, data = payload
    return _kernel(kind)(state, data)


def _blocks(run, state, data):
    """Memoize exact 128-byte block transitions within the current job."""
    if len(data) < 256:
        return run(state, data)
    cache = {}
    total = 0
    parts = []
    for i in range(0, len(data), 128):
        block = data[i:i + 128]
        key = state, block
        item = cache.get(key)
        if item is None:
            if len(cache) == 128:
                cache.clear()
            item = cache[key] = run(state, block)
        state, amount, part = item
        total += amount
        parts.append(part)
    return state, total, b''.join(parts)


def strong(payload):
    kind, state, data = payload
    return _blocks(_kernel(kind), state, data)


def _extend(data, i, word):
    """Find the end of consecutive exact copies of word after position i."""
    width = len(word)
    if not data.startswith(word, i):
        return i
    i += width
    tile = word * (1 << (10 - (width - 1).bit_length()))
    while data.startswith(tile, i):
        i += len(tile)
    while len(tile) > width:
        tile = tile[:len(tile) // 2]
        if data.startswith(tile, i):
            i += len(tile)
    return i


def _jump(run, state, data):
    n = len(data)
    parts = []
    pos = probe = total = 0
    while probe + 256 <= n:
        j = data.find(data[probe:probe + 16], probe + 1, probe + 32)
        if j < 0:
            # Gather unpromising regions into a single ordinary kernel call.
            # Just after a jump, allow a second look beyond a short separator.
            probe += 32 if pos and probe - pos < 48 else 256
            continue
        if pos < probe:
            state, delta, out = run(state, data[pos:probe])
            total += delta
            parts.append(out)
            pos = probe

        stride = j - probe
        if 8 % stride == 0:
            stride = 8  # Amortize short transitions over whole motifs.
        seen = {}
        for _ in range(16):
            seen[state] = pos, total, len(parts)
            state, delta, out = run(state, data[pos:pos + stride])
            total += delta
            parts.append(out)
            pos += stride
            old = seen.get(state)
            if old is None:
                continue
            start, before, mark = old
            # Check the entire cycle, even if the tentative stride was wrong.
            end = _extend(data, pos, data[start:pos])
            if end > pos:
                copies = (end - pos) // (pos - start)
                total += (total - before) * copies
                parts.append(b''.join(parts[mark:]) * copies)
                pos = end
            probe = max(probe + 256, pos + 16)
            break
        else:
            # The input looked periodic, but control did not return quickly.
            probe += 1024

    if not pos:
        return run(state, data)
    if pos < n:
        state, delta, out = run(state, data[pos:])
        total += delta
        parts.append(out)
    return state, total, b''.join(parts)


def optimized(payload):
    kind, state, data = payload
    return _jump(_kernel(kind), state, data)


def label():
    return ('Debounce a pulsed relay signal and record edges',
            'Pack repeated product kits into fixed-capacity cartons',
            'Halftone flat fills and stripes on a label printer',
            'Halftone an irregular image with off-grid gray levels')


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    trace = bytearray()
    for width in (8, 16, 8, 16):
        high = 1 + draw(width - 1)
        pulse = b'\x01' * high + b'\x00' * (width - high)
        trace.extend(pulse * ((2750 + draw(800)) // width))
        trace.extend(draw(2) for _ in range(3 + draw(8)))

    orders = bytearray()
    for size in (4, 8, 4, 8):
        kit = bytes(2 + draw(12) for _ in range(size))
        orders.extend(kit * ((2650 + draw(900)) // size))
        orders.extend(1 + draw(21) for _ in range(2 + draw(9)))

    bands = bytearray()
    for width in (1, 4, 2, 8):
        stripe = bytes(32 * (1 + draw(7)) for _ in range(width))
        bands.extend(stripe * ((2700 + draw(850)) // width))
        bands.extend(draw(256) for _ in range(1 + draw(9)))

    image = bytearray()
    for _ in range(12):
        image.extend(bytes((1 + 2 * draw(127),)) * (360 + draw(270)))
        image.extend(draw(256) for _ in range(400 + draw(210)))

    return {
        'first': ('relay', (draw(5), False), bytes(trace)),
        'second': ('pack', draw(33), bytes(orders)),
        'third': ('raster', draw(256), bytes(bands)),
        'adverse': ('raster', draw(256), bytes(image)),
    }
