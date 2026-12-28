"""Exact loop replay in a raw stream of action bytes. Run for a differential demo."""

from dataclasses import dataclass
from random import Random


STRIDE = 16
WINDOW = 2048


@dataclass
class Work:
    calls: int = 0
    batches: int = 0
    probes: int = 0
    occupied: int = 0
    candidates: int = 0
    trials: int = 0
    trial_bytes: int = 0
    jumps: int = 0
    extensions: int = 0
    extension_bytes: int = 0
    replay_bytes: int = 0
    scratch_bytes: int = 0
    writes: int = 0


def direct(data, step, initial=0):
    state, total, out = initial, 0, bytearray()
    for action in data:
        state, delta, emitted = step(state, action)
        total += delta
        out.extend(emitted)
    return state, total, bytes(out)


def _more(data, view, start, period, work):
    """One extra copy is proved. Find the maximal whole-copy count."""
    pos = start + period
    limit = (len(data) - pos) // period
    copies = 1
    cap = WINDOW // period
    while copies < limit:
        count = min(copies, cap, limit - copies)
        width = count * period
        work.extensions += 1
        work.extension_bytes += width
        if data.startswith(view[start:start + width], pos + copies * period):
            copies += count
            continue

        # The next 'count' copies fail together. Narrow that gap once.
        high = copies + count
        while high - copies > 1:
            mid = (copies + high) // 2
            width = (mid - copies) * period
            work.extensions += 1
            work.extension_bytes += width
            if data.startswith(view[start:start + width], pos + copies * period):
                copies = mid
            else:
                high = mid
        break
    return copies


def _emit(out, offset, period, copies, work):
    width = len(out) - offset
    if not width:
        return
    # Limit each temporary to the output for at most WINDOW actions.
    group = min(copies, WINDOW // period)
    block = out[offset:]
    work.scratch_bytes += width
    if group > 1:
        block = block * group
        work.scratch_bytes += len(block)
    full, tail = divmod(copies, group)
    for _ in range(full):
        out.extend(block)
    if tail:
        out.extend(memoryview(block)[:tail * width])
    work.writes += full + bool(tail)
    work.replay_bytes += copies * width


def jump(data, step, initial=0, *, guard=True):
    """Return (direct result, work). Disabling guard is for the ablation only."""
    n = len(data)
    work = Work()
    if n < 5 * STRIDE:
        work.calls = n
        return direct(data, step, initial), work

    view = memoryview(data)
    table = [None] * 256
    state, total, out = initial, 0, bytearray()
    pos = credit = 0
    while pos < n:
        if n - pos >= STRIDE:
            slot = (17 * state + data[pos]) & 255
            old = table[slot]
            table[slot] = pos, state, total, len(out)
            work.probes += 1
            if old is not None:
                work.occupied += 1
                start, before, base, offset = old
                period = pos - start
                if before == state and period <= WINDOW and pos + period <= n:
                    work.candidates += 1
                    if not guard or period <= credit:
                        credit = 0
                        work.trials += 1
                        work.trial_bytes += period
                        if data.startswith(view[start:pos], pos):
                            copies = _more(data, view, start, period, work)
                            total += copies * (total - base)
                            _emit(out, offset, period, copies, work)
                            pos += copies * period
                            work.jumps += 1
                            continue

        end = min(n, pos + STRIDE)
        for action in view[pos:end]:
            state, delta, emitted = step(state, action)
            total += delta
            out.extend(emitted)
        work.calls += end - pos
        work.batches += 1
        credit = min(WINDOW, credit + (end - pos) // 4)
        pos = end
    return (state, total, bytes(out)), work


def fields(quoted, char):
    """Count fields terminated by unquoted commas or line feeds. Emit row ends."""
    if char == 34:
        return quoted ^ 1, 0, b""
    if not quoted and char in (44, 10):
        return quoted, 1, b"\n" if char == 10 else b""
    return quoted, 0, b""


def packing(load, sku):
    """Next fit in capacity 61. Count waste and emit the load of each sealed bin."""
    size = 1 + sku % 32
    if load + size > 61:
        return size, 61 - load, bytes([load])
    return load + size, 0, b""


def halftone(error, value):
    """Carry quantization error. Count white pixels and emit the binary image."""
    white, carry = divmod(error + value, 255)
    return carry, white, b"\xff" if white else b"\x00"


def decoy():
    # Distinct stride leads within a window. Only the final byte of each window changes.
    window = b"".join(bytes([x]) + b"." * 15 for x in range(128, 256))
    return b"".join(window[:-1] + bytes([65 + i]) for i in range(16))


def examples():
    rng = Random(1)
    noise = bytes(int(rng.random() * 256) for _ in range(32768))
    for name, step, word in (
        ("fields", fields, b'5,"red,blue",19\n'),
        ("packing", packing, bytes([2, 5, 9, 6, 1, 7, 4])),
        ("halftone", halftone, b"\x55"),
    ):
        run = (word * (32768 // len(word) + 1))[:32768]
        yield name, step, run
        yield name + "-switch", step, (
            run[:8189] + noise[8189:16386] + run[16386:24559] + noise[24559:]
        )
    yield "unrelated", packing, noise
    yield "short-bursts", fields, (b"x" * 31 + b"y" * 31) * 512
    yield "long-cycle", halftone, b"\x01" * 32768
    yield "decoy", fields, decoy()


def demo():
    print("case direct output", *vars(Work()))
    for name, step, data in examples():
        expected = direct(data, step)
        for guard in ((True, False) if name in ("packing", "decoy") else (True,)):
            result, work = jump(data, step, guard=guard)
            assert result == expected
            if guard:
                assert 4 * work.trial_bytes <= work.calls
                assert work.extension_bytes <= 3 * (len(data) - work.calls)
            label = name if guard else name + "-unguarded"
            print(label, len(data), len(result[2]), *vars(work).values())


if __name__ == "__main__":
    demo()
