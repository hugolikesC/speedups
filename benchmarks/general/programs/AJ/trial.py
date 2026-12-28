"""Discover repeated action runs and replay state cycles with ordered output."""

from random import Random


def _frames(data, used):
    sealed = bytearray()
    waste = 0
    for size in data:
        fill = used + size
        if fill > 255:
            sealed.append(used)
            waste += 255 - used
            used = size
        else:
            used = fill
    return used, waste, bytes(sealed)


def _export(data, quoted):
    parts = data.split(b'"')
    count = 0
    for i in range(quoted, len(parts), 2):
        part = parts[i]
        count += part.count(b",")
        parts[i] = part.replace(b",", b"\t")
    return quoted ^ ((len(parts) - 1) & 1), count, b'"'.join(parts)


def _screen(data, error):
    pixels = bytearray()
    for tone in data:
        error += tone
        if error >= 255:
            error -= 255
            pixels.append(255)
        else:
            pixels.append(0)
    return error, pixels.count(255), bytes(pixels)


def _machine(tag):
    if tag == "frames":
        return _frames
    if tag == "export":
        return _export
    if tag == "screen":
        return _screen
    raise ValueError("unknown operation")


def direct(payload):
    tag, state, data = payload
    return _machine(tag)(data, state)


def _cached(run, data, state):
    """Exact, nonlocal memoization of fixed chunks and their entry states."""
    cache = {}
    pieces = []
    total = 0
    for pos in range(0, len(data), 128):
        chunk = data[pos:pos + 128]
        key = state, chunk
        result = cache.get(key)
        if result is None:
            result = cache[key] = run(chunk, state)
        state, delta, fragment = result
        total += delta
        pieces.append(fragment)
    return state, total, b"".join(pieces)


def strong(payload):
    tag, state, data = payload
    return _cached(_machine(tag), data, state)


def _copies(data, view, pos, width):
    """Certify at least 128 repeated bytes, then find the last whole copy."""
    limit = (len(data) - pos) // width
    extra = max(2, (127 + width) // width)
    if extra >= limit or not data.startswith(view[pos:pos + extra * width], pos + width):
        return 0
    done = 1 + extra
    while done < limit:
        step = min(done, limit - done)
        if data.startswith(view[pos:pos + step * width], pos + done * width):
            done += step
            continue
        high = done + step
        while high - done > 1:
            mid = (done + high) // 2
            if data.startswith(view[pos:pos + (mid - done) * width], pos + done * width):
                done = mid
            else:
                high = mid
        break
    return done


def _replay(run, data, start, width, copies, state):
    """Only identical control at a word boundary permits a jump."""
    word = data[start:start + width]
    after, total, fragment = run(word, state)
    if after == state:
        return state, total * copies, fragment * copies, True

    seen = {state: (0, 0, 0)}
    state = after
    out = bytearray(fragment)
    i = 1
    jumped = False
    budget = min(16, copies // 2, width * copies // 64)
    while i <= budget:
        previous = seen.get(state)
        if previous is not None:
            j, base, offset = previous
            times = (copies - i) // (i - j)
            total += times * (total - base)
            out.extend(out[offset:] * times)
            i += times * (i - j)
            jumped = True
            break
        if i == budget:
            break
        seen[state] = i, total, len(out)
        state, delta, fragment = run(word, state)
        out.extend(fragment)
        total += delta
        i += 1

    if i < copies:
        state, delta, fragment = run(data[start + i * width:start + copies * width], state)
        out.extend(fragment)
        total += delta
    return state, total, bytes(out), jumped


def _jump(run, data, state):
    view = memoryview(data)
    pos = literal = total = 0
    pieces = []
    while pos + 128 < len(data):
        # A short anchor proposes a period. Even an overlapping hit needs proof.
        following = data.find(data[pos:pos + 12], pos + 1, pos + 268)
        if following != -1:
            width = following - pos
            copies = _copies(data, view, pos, width)
            if copies:
                if literal < pos:
                    state, delta, part = run(data[literal:pos], state)
                    total += delta
                    pieces.append(part)
                state, delta, part, jumped = _replay(run, data, pos, width, copies, state)
                total += delta
                pieces.append(part)
                pos += width * copies
                literal = pos
                if not jumped:
                    # Input repeats can hide long state cycles. Batch the next
                    # eight probe intervals into the pending literal region.
                    pos += 1024
                continue
        pos += 128

    if not pieces:
        return run(data, state)
    if literal < len(data):
        state, delta, part = run(data[literal:], state)
        total += delta
        pieces.append(part)
    return state, total, b"".join(pieces)


def optimized(payload):
    tag, state, data = payload
    return _jump(_machine(tag), data, state)


def label():
    return (
        "Fill 255-byte frames with repeating groups of message sizes",
        "Convert unquoted commas to tabs in repeated status rows",
        "Render a tiled grayscale ramp with carried quantization error",
        "Render short flat bands with long quantization cycles",
    )


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    # Two production lots with distinct message mixes.
    sizes = (bytes(12 + pick(52) for _ in range(8)) * (510 + pick(55))
             + bytes(6 + pick(64) for _ in range(13)) * (275 + pick(48)))
    frames = ("frames", pick(256), sizes)

    def status(side):
        return b'R%03d,"dock,%s",%02d.%d,CLOSED,%02d\n' % (
            pick(1000), side, 10 + pick(30), pick(10), pick(100))

    rows = (status(b"west") * (140 + pick(20))
            + status(b"east") * (100 + pick(20)))
    export = ("export", 0, rows)

    # Complementary halves preserve average coverage across a tile.
    half = 12 + pick(12)
    ramp = bytes((120 * i) // half + pick(8) for i in range(half))
    tile = ramp + bytes(255 - x for x in reversed(ramp))
    screen = ("screen", pick(255), tile * (8192 // len(tile)))

    # Each tone is coprime to 255, so one pixel takes 255 steps to recur.
    tones = (1, 7, 19, 31, 43, 64, 83, 98, 113, 127, 149, 181, 223, 251)
    bands = b"".join(bytes([tones[pick(len(tones))]]) * (160 + pick(193))
                     for _ in range(32))
    return {"first": frames, "second": export, "third": screen,
            "adverse": ("screen", pick(255), bands)}
