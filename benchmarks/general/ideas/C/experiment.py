"""Exact jumps over repeated control states, with no cross-call cache."""


def _walk(step, state, count, out):
    q, x, y, z = state
    for _ in range(count):
        q, d, w, local, piece = step(q)
        z += x * w + local
        x += d
        y += w
        out.extend(piece)
    return (q, x, y, z), bytes(out)


def direct(step, state, count):
    """Plain loop. The state is (control, position, weight, score)."""
    return _walk(step, state, count, bytearray())


def _emit(out, start, tail, copies):
    """Assemble a prefix, whole periods and a partial period in order."""
    width = len(out) - start
    if width == 0:
        return bytes(out), 0, 0
    if start == tail == 0:
        return bytes(out) * copies, width, 0

    # Eight blocks cover all complete copies. The tail can contain a
    # whole period of bytes when only silent steps remain in the period.
    group = (copies + 7) // 8
    source = memoryview(out)
    if group == 1:
        block = source[start:]
        scratch = 0
    else:
        body = out[start:]
        body *= group
        block = memoryview(body)
        scratch = len(body)
    full, extra = divmod(copies * width + tail - start, len(block))
    pieces = [block] * (full + 1)
    pieces[0] = source[:start]
    if extra:
        pieces.append(block[:extra])
    return b"".join(pieces), scratch, len(pieces)


def jump(step, state, count, *, budget=64, report=None):
    """Repeat a pure control transition. See idea.md for the exact contract."""
    if report is not None:
        report.clear()
    if count < 8 or budget <= 0:
        return direct(step, state, count)

    # Use one plain key type. In particular, True can compare equal to 1.
    q, x, y, z = state
    kind = type(q)
    if kind is not int and kind is not str and kind is not bytes:
        if report is not None:
            report.update(checks=1)
        return direct(step, state, count)

    limit = min(count // 2, budget)
    seen = {}
    history = []
    out = bytearray()
    for i in range(limit + 1):
        if i and type(q) is not kind:
            break
        j = seen.setdefault(q, i)
        if j < i:
            copies, r = divmod(count - j, i - j)
            _, x0, y0, z0, begin = history[j]
            last, xr, yr, zr, tail = history[j + r]
            shift = copies * (x - x0)
            weight = y - y0
            # Each translated copy and the partial tail start farther along.
            score = (zr + copies * (z - z0)
                     + shift * weight * (copies - 1) // 2
                     + shift * (yr - y0))
            result = last, xr + shift, yr + copies * weight, score
            del history, seen
            data, scratch, parts = _emit(out, begin, tail, copies)
            if report is not None:
                report.update(checks=i + 1, lookups=i + 1, entries=i, snapshots=i,
                              period=i - j, copies=copies, tail=r, scratch=scratch, parts=parts)
            return result, data

        if i == limit:
            break
        history.append((q, x, y, z, len(out)))
        q, d, w, local, piece = step(q)
        z += x * w + local
        x += d
        y += w
        out.extend(piece)

    # Continue from the work already done, with no more dictionary lookups.
    if report is not None:
        report.update(checks=i + 1, lookups=len(seen), entries=len(seen),
                      snapshots=len(history))
    del history, seen
    return _walk(step, (q, x, y, z), count - i, out)


def stock(day):
    """Daily net receipts. Score is the sum of closing inventories."""
    change = (72, -12, -9, -14, -15, -8, -7)[day]
    return (day + 1) % 7, change, 1, change, b""


def border(side):
    """Relative pen commands and the integral of x dy on an axis-aligned path."""
    dx, dy, command = ((3, 0, b"h3"), (0, 2, b"v2"),
                       (2, 0, b"h2"), (0, -1, b"v-1"))[side]
    return (side + 1) % 4, dx, dy, 0, command


def dispatch(slot):
    """Fixed service order after a startup job. Sum weighted completion times."""
    if slot < 0:
        return 0, 14, 4, 56, b"S"
    duration, priority, queue = ((3, 2, b"A"), (1, 1, b"B"), (4, 3, b"A"),
                                 (2, 1, b"A"), (5, 2, b"C"))[slot]
    return (slot + 1) % 5, duration, priority, duration * priority, queue


def dense(q):
    if q == 0:
        return 1, 0, 0, 0, b"!"
    return 1, 0, 0, 0, b"." * 512


def outside(q):
    return (q + 1) % 65, 1, 1, 0, b""


def unique(q):
    return q + 1, 1, 0, q, b""


class Meter:
    """External counters used only for the demonstration."""

    def __init__(self, step):
        self.step = step
        self.calls = self.appended = 0

    def __call__(self, q):
        result = self.step(q)
        self.calls += 1
        self.appended += len(result[-1])
        return result


def demonstrate():
    zero = (0, 0, 0, 0)
    cases = (
        ("stock", stock, (0, 120, 0, 0), 3653),
        ("border", border, zero, 4096),
        ("dispatch", dispatch, (-1, 0, 0, 0), 1003),
        ("tiny", stock, zero, 5),
        ("outside", outside, zero, 4096),
        ("unique", unique, zero, 4096),
        ("dense", dense, zero, 129),
    )
    print("name direct_calls jump_calls lookups entries snapshots bytes direct_writes jump_writes join_parts")
    for name, step, state, n in cases:
        plain, trial = Meter(step), Meter(step)
        info = {}
        expected = direct(plain, state, n)
        actual = jump(trial, state, n, report=info)
        if actual != expected or plain.calls != n:
            raise AssertionError(name)
        length = len(actual[1])
        print(name, plain.calls, trial.calls, info.get("lookups", 0),
              info.get("entries", 0), info.get("snapshots", 0), length,
              plain.appended + length, trial.appended + info.get("scratch", 0) + length,
              info.get("parts", 0))


if __name__ == "__main__":
    demonstrate()
