"""Exact jumps for pure byte transducers, with a direct comparison."""

from dataclasses import dataclass


FRAME = 256
SEED = 16
LIMIT = 16                    # SEED * LIMIT <= FRAME
VERIFY_BYTES = 1024
OUTPUT_BYTES = 8192


@dataclass
class Work:
    calls: int = 0
    walks: int = 0
    probes: int = 0
    hits: int = 0
    trials: int = 0
    saves: int = 0
    cycles: int = 0
    tests: int = 0
    span: int = 0
    patterns: int = 0
    jumps: int = 0
    replay: int = 0
    scratch: int = 0
    writes: int = 0


def _walk(step, data, i, stop, state, total, out, work):
    work.calls += stop - i
    work.walks += 1
    for k in range(i, stop):
        state, delta, fragment = step(state, data[k])
        total += delta
        out.extend(fragment)
    return state, total


def direct(step, state, data):
    """Return ((final control, integer total, exact output bytes), work)."""
    work, out = Work(), bytearray()
    state, total = _walk(step, data, 0, len(data), state, 0, out, work)
    return (state, total, bytes(out)), work


def _match(data, start, i, work):
    # Only skip exact copies of the actual input that closed the cycle.
    pattern = data[start:i]
    unit = len(pattern)
    work.patterns += unit
    growing = True
    while i + unit <= len(data):
        size = len(pattern)
        if i + size <= len(data):
            work.tests += 1
            work.span += size
            if data.startswith(pattern, i):
                i += size
                if growing:
                    if 2 * size <= VERIFY_BYTES and i + 2 * size <= len(data):
                        pattern *= 2
                        work.patterns += len(pattern)
                    continue
        # A failed or too-long tile can still contain shorter exact copies.
        growing = False
        if size == unit:
            break
        pattern = pattern[:size // 2]
        work.patterns += len(pattern)
    return i


def _emit(out, offset, copies, work):
    size = len(out) - offset
    if not size:
        return
    work.replay += size * copies
    part = out[offset:]
    work.scratch += size
    per = min(copies, max(1, OUTPUT_BYTES // size))
    bulk = part
    if per > 1:
        bulk = part * per
        work.scratch += len(bulk)
    blocks, tail = divmod(copies, per)
    for _ in range(blocks):
        out.extend(bulk)
    work.writes += blocks
    if tail:
        out.extend(part * tail)
        work.scratch += size * tail
        work.writes += 1


def jump(step, state, data):
    """Like direct for pure steps with immutable, value-semantic control."""
    work, out = Work(), bytearray()
    i = total = 0
    n = len(data)
    while i < n:
        stop = min(n, i + FRAME)
        if stop - i == FRAME:
            work.probes += 1
            # A small overlapping repeat suggests where to sample state.
            j = data.find(data[i:i + SEED], i + 1, i + 2 * SEED)
            if j >= 0:
                work.hits += 1
                stride = j - i
                boundary = 0
                for trial in range(LIMIT):
                    # Brent's schedule keeps just one entry, without hashing.
                    if trial == boundary:
                        anchor, start, before, offset = state, i, total, len(out)
                        work.saves += 1
                        boundary = 2 * boundary + 1
                    work.trials += 1
                    state, total = _walk(step, data, i, i + stride, state,
                                         total, out, work)
                    i += stride
                    if not (state == anchor):
                        continue
                    work.cycles += 1
                    end = _match(data, start, i, work)
                    if end > i:
                        copies = (end - i) // (i - start)
                        total += copies * (total - before)
                        _emit(out, offset, copies, work)
                        work.jumps += 1
                        i = end
                        # Step over a short separator before the next probe.
                        stop = max(stop, min(n, i + SEED))
                    break
                else:
                    # Periodic-looking input, but the control did not return.
                    stop = min(n, stop + 3 * FRAME)
                del anchor
        # Finish at least one frame, including after a failed or tiny jump.
        if i < stop:
            state, total = _walk(step, data, i, stop, state, total, out, work)
            i = stop
    return (state, total, bytes(out)), work


def line_endings(cr, byte):
    """Normalize CR, LF and CRLF to LF. Count logical newlines."""
    if byte == 10 and cr:
        return False, 0, b''
    if byte in (10, 13):
        return byte == 13, 1, b'\n'
    return False, 0, bytes((byte,))


def switch(state, reading):
    """Hysteresis filter. Count active ticks and report switching edges."""
    level, active = state
    level = min(5, level + 1) if reading else max(0, level - 1)
    now = level == 5 or (active and level != 0)
    edge = b'' if now == active else (b'+' if now else b'-')
    return (level, now), int(now), edge


def pack(used, weight):
    """Next-fit cartons of capacity 13. Charge waste on closure, emit fills."""
    if used + weight > 13:
        return weight, 13 - used, bytes((used,))
    return used + weight, 0, b''


def threshold(count, byte):
    count += 1
    return count, 0, b'!' if count == 1001 else b''


def expand(state, byte):
    return state, 0, bytes((byte,)) * 64


def examples():
    yield 'lines', line_endings, False, b'  \r\n' * 3072 + b'end\r' + b'\n' * 4099
    trace = (b'\0' * 1831 + b'\1\0\1' + b'\1' * 2197 + b'\0\1') * 4
    yield 'switch', switch, (0, False), trace
    yield 'cartons', pack, 2, bytes((3, 2, 1, 2)) * 4096 + b'\x04'
    yield 'drift', threshold, 0, b'a' * 16384
    yield 'period17', line_endings, False, bytes(range(17)) * 960
    yield 'partial', line_endings, False, (b'x' * 17 + b'y' * 239) * 64
    yield 'dense', expand, 0, b'x' * 8192


def main():
    print('case N L total calls walks probes hits trials saves cycles tests span '
          'patterns jumps replay scratch writes')
    for name, step, initial, data in examples():
        expected, base = direct(step, initial, data)
        actual, work = jump(step, initial, data)
        assert expected == actual and base.calls == len(data)
        print(name, base.calls, len(actual[2]), actual[1], *vars(work).values())


if __name__ == '__main__':
    main()
