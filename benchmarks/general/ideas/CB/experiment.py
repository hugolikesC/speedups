"""Exact repeated actions with bounded probing and bounded output scratch."""

from dataclasses import dataclass


MIN_RUN = 64
TILE = 4096


@dataclass
class Work:
    runs: int = 0
    calls: int = 0
    tests: int = 0
    extra: int = 0
    marks: int = 0
    matches: int = 0
    jumps: int = 0
    replay_bytes: int = 0
    tile_bytes: int = 0
    writes: int = 0


def direct(step, state, runs, total=0):
    out = bytearray()
    work = Work()
    for action, count in runs:
        work.runs += 1
        work.calls += count
        for _ in range(count):
            state, delta, piece = step(state, action)
            total += delta
            out.extend(piece)
    return (state, total, bytes(out)), work


def _replay(out, offset, copies, skipped, work):
    width = len(out) - offset
    if not width:
        return True
    # Spend at most 1/8 of replay volume on a reusable tile. Reject before
    # allocating if even that tile cannot batch four actions per write.
    units = min(TILE // width, copies // 8)
    if not units:
        return False
    full, tail = divmod(copies, units)
    writes = full + int(tail != 0)
    if 4 * writes > skipped:
        return False
    tile = out[offset:]
    tile *= units
    for _ in range(full):
        out.extend(tile)
    if tail:
        out.extend(memoryview(tile)[:tail * width])
    work.tile_bytes += len(tile)
    work.replay_bytes += copies * width
    work.writes += writes
    return True


def jump(step, state, runs, total=0, *, finish_window=True):
    out = bytearray()
    work = Work()
    for action, count in runs:
        work.runs += 1
        if count >= MIN_RUN:
            budget = count // 9
            start, mark, subtotal, offset = 0, state, total, len(out)
            work.marks += 1
            for i in range(1, budget + 1):
                state, delta, piece = step(state, action)
                total += delta
                out.extend(piece)
                found = state == mark
                if found:
                    break
                if i == 2 * start + 1 and i < budget:
                    # Windows begin after 0, 1, 3, 7, ... completed actions.
                    start, mark, subtotal, offset = i, state, total, len(out)
                    work.marks += 1
            work.tests += i
            # A truncated window misses some power-of-two periods. Close it
            # with one equality test only if eight more copies would fit.
            end = 2 * start + 1
            if (finish_window and not found and i < end
                    and count - end >= 8 * (end - start)):
                for _ in range(i, end):
                    state, delta, piece = step(state, action)
                    total += delta
                    out.extend(piece)
                i = end
                found = state == mark
                work.tests += 1
                work.extra += 1
            if found:
                work.matches += 1
                period = i - start
                copies = (count - i) // period
                skipped = copies * period
                if _replay(out, offset, copies, skipped, work):
                    total += copies * (total - subtotal)
                    count -= skipped
                    work.jumps += 1
            count -= i
            work.calls += i
        # The probe is committed even on a miss or a rejected replay.
        work.calls += count
        for _ in range(count):
            state, delta, piece = step(state, action)
            total += delta
            out.extend(piece)
    return (state, total, bytes(out)), work


def queue(depth, change):
    """Net arrivals per tick. Count overflow and log entry to full or empty."""
    raw = depth + change
    new = min(31, max(0, raw))
    event = b""
    if new != depth:
        event = b"F" if new == 31 else b"E" if new == 0 else b""
    return new, max(0, raw - 31), event


def raster(error, level):
    """One-bit error diffusion on a flat run of pixels, with an ink tally."""
    dot, error = divmod(error + level, 256)
    return error, dot, b"\xff" if dot else b"\x00"


def keyboard(state, key):
    """One poll per millisecond. Count presses including automatic repeats."""
    held, wait = state
    if key != held:
        up = b"-" + held if held else b""
        down = b"+" + key if key else b""
        return (key, 400 if key else 0), int(bool(key)), up + down
    if not key:
        return state, 0, b""
    if wait == 1:
        return (key, 30), 1, b"=" + key
    return (key, wait - 1), 0, b""


def deadline(tick, due):
    return tick + 1, 0, b"!" if tick + 1 == due else b""


def frame(state, payload):
    return state, 1, payload


def cases():
    yield "queue", queue, 0, ((3, 4096), (-2, 2048), (4, 1024))
    yield "raster", raster, 0, ((85, 8193), (192, 3001), (0, 1001), (256, 257))
    yield "keys", keyboard, (b"", 0), ((b"", 8000), (b"x", 5731),
                                        (b"y", 615), (b"", 1200))
    yield "deadline", deadline, 0, ((5000, 9000),)
    yield "tile-row", raster, 0, ((85, 4096),)
    yield "warmup", keyboard, (b"", 0), ((b"x", 4300),)
    yield "frames", frame, 0, ((b"f" * 1536, 513),)
    yield "churn", raster, 0, ((0, 1), (255, 1)) * 1024


def demo():
    print("case runs direct jump tests extra marks matches jumps bytes replay tile writes")
    for name, step, state, runs in cases():
        expected, base = direct(step, state, runs)
        actual, w = jump(step, state, runs)
        assert actual == expected
        assert w.runs == base.runs and w.calls <= base.calls
        assert 8 * w.tests <= base.calls
        assert 8 * w.tile_bytes <= w.replay_bytes <= len(actual[2])
        assert 4 * w.writes <= base.calls - w.calls
        print(name, w.runs, base.calls, w.calls, w.tests, w.extra, w.marks, w.matches,
              w.jumps, len(actual[2]), w.replay_bytes, w.tile_bytes, w.writes)
        if name == "tile-row":
            plain, p = jump(step, state, runs, finish_window=False)
            assert plain == expected
            print("no-close", p.runs, base.calls, p.calls, p.tests, p.extra,
                  p.marks, p.matches, p.jumps, len(plain[2]), p.replay_bytes,
                  p.tile_bytes, p.writes)


if __name__ == "__main__":
    demo()
