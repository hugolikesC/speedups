"""Demand-driven repair with cancellable writes and shared prefix replies."""

from heapq import heappop, heappush
from itertools import chain
from struct import Struct


def _stock(rows, out):
    def refresh(starts, k):
        old_size = len(out)
        if k > old_size:
            starts.append(old_size)
            out.extend([None] * (k - old_size))
        done = -1
        for i in starts:
            if i <= done:
                continue
            level = out[i - 1][0] if i else 32
            while i < k:
                raw = level + rows[i]
                level = 0 if raw < 0 else 64 if raw > 64 else raw
                old = out[i]
                out[i] = (level, raw - level)
                done = i
                if old is not None and old[0] == level and type(old[0]) is type(level):
                    break
                i += 1
            else:
                return k < old_size
        return False

    return refresh


def _document(rows, out):
    numbers = [0]
    labels = [""]

    def refresh(starts, k):
        old_size = len(out)
        if k > old_size:
            starts.append(old_size)
            numbers.extend([None] * (k - old_size))
            out.extend([None] * (k - old_size))
        done = -1
        for i in starts:
            if i <= done:
                continue
            number = numbers[i]
            while i < k:
                line = rows[i]
                if line.startswith("* "):
                    number += 1
                    if number == len(labels):
                        labels.append(str(number) + ". ")
                    out[i] = labels[number] + line[2:]
                else:
                    number = 0
                    out[i] = line
                done = i
                i += 1
                if numbers[i] == number:
                    break
                numbers[i] = number
            else:
                return k < old_size and rows[k].startswith("* ")
        return False

    return refresh


def _translation(block, origin):
    """Pack four columns of exact readings into independent biased lanes."""
    values = tuple(chain.from_iterable(block))
    low, high = min(values), max(values)
    for width, code in ((2, "h"), (4, "i"), (8, "q")):
        sign = 1 << (8 * width - 1)
        if -sign // 2 <= low and high < sign // 2:
            break
    else:
        return None
    size = len(values) * width
    unit = int.from_bytes((1).to_bytes(width, "little") * len(values), "little")
    bias = unit * sign
    packed = Struct(f"<{len(values)}{code}").pack(*values)
    base = int.from_bytes(packed, "little") ^ bias
    unpack = Struct("<4" + code).iter_unpack

    def translate(start):
        delta = start - origin
        if low + delta < -sign or high + delta >= sign:
            return None
        data = ((base + delta * unit) ^ bias).to_bytes(size, "little")
        return list(unpack(data))

    return translate


def _sensor(rows, out):
    anchors = bytearray()
    previous = packed = None
    integral = True

    def refresh(starts, k):
        nonlocal previous, packed, integral
        limit = min(k, len(out))
        suspend = False
        if starts:
            saved, template = previous, packed
            previous = packed = None
            for j, i in enumerate(starts):
                anchor, a, b, c, d = rows[i]
                anchors[i] = anchor is not None
                a += anchor if anchor is not None else (out[i - 1][3] if i else 0)
                b += a
                c += b
                d += c
                old = out[i][3]
                out[i] = a, b, c, d
                if not integral or not (type(a) is type(b) is type(c) is type(d) is int):
                    # A rounded sum need not be translation invariant.
                    integral = False
                    for t in range(i + 1, limit):
                        anchor, a, b, c, last = rows[t]
                        anchors[t] = anchor is not None
                        a += d if anchor is None else anchor
                        b += a
                        c += b
                        d = last + c
                        out[t] = a, b, c, d
                    suspend = k < len(out)
                    break
                if d == old:
                    continue
                lo = i + 1
                stop = starts[j + 1] if j + 1 < len(starts) else limit
                reset = anchors.find(1, lo, stop)
                hi = reset if reset >= 0 else stop
                if hi == k and k < len(out) and not anchors[k]:
                    suspend = True
                if lo == hi:
                    continue
                shifted = None
                # A second long shift of exactly the same untouched range
                # admits a template. Any intervening repair retires it.
                if len(starts) == 1 and hi - lo >= 32:
                    previous = (lo, hi)
                    if saved == previous:
                        if template is None:
                            template = _translation(out[lo:hi], old) or False
                        packed = template
                        if template:
                            shifted = template(d)
                if shifted is None:
                    delta = d - old
                    shifted = [(u + delta, v + delta, w + delta, z + delta)
                               for u, v, w, z in out[lo:hi]]
                out[lo:hi] = shifted

        last = out[-1][3] if out else 0
        for i in range(len(out), k):
            anchor, a, b, c, d = rows[i]
            anchors.append(anchor is not None)
            a += last if anchor is None else anchor
            b += a
            c += b
            last = d + c
            if not (type(a) is type(b) is type(c) is type(last) is int):
                integral = False
            out.append((a, b, c, last))
        return suspend

    return refresh


def improved(payload):
    kind, initial, requests = payload
    rows, out = [], []
    factory = _stock if kind == "stock" else _document if kind == "document" else _sensor
    refresh = factory(rows, out)
    # Each position occurs once in the min-heap, even with many unseen writes.
    queue, writes, barriers = [], {}, set()
    cache, sizes = {}, []
    replies = []
    for patch, k in requests:
        if not patch and (not queue or queue[0] >= k) and k in cache:
            replies.append(cache[k])
            continue
        if len(patch) > 1 and k == len(initial):
            # The entire queue will drain. Use a single sort for the batch.
            writes.update(patch)
            queue = sorted(writes, reverse=True)
            pop = list.pop
        else:
            for i, value in patch:
                if i not in writes:
                    heappush(queue, i)
                writes[i] = value
            pop = heappop

        covered = len(out)
        if k > covered:
            rows.extend(initial[covered:k])
        starts = []
        while queue and queue[0] < k:
            i = pop(queue)
            value = writes.pop(i)
            if i < covered:
                if i in barriers:
                    barriers.remove(i)
                elif rows[i] is value:
                    continue
                elif type(rows[i]) is type(value) and rows[i] == value:
                    if kind in ("stock", "document") or all(
                            type(a) is type(b) for a, b in zip(rows[i], value)):
                        continue
                starts.append(i)
            rows[i] = value

        if starts:
            first = starts[0]
            # An untouched prefix survives edits and repairs farther right.
            while sizes and -sizes[0] > first:
                del cache[-heappop(sizes)]
        if starts or k > covered:
            if refresh(starts, k):
                # An incoming state changed at k. Even a write restoring
                # the original row must not cancel this repair.
                if k not in writes:
                    heappush(queue, k)
                    writes[k] = rows[k]
                barriers.add(k)

        reply = cache.get(k)
        if reply is None:
            if k == len(out):
                reply = tuple(out)
            elif sizes and -sizes[0] > k:
                reply = cache[-sizes[0]][:k]
            else:
                reply = tuple(out[:k])
            cache[k] = reply
            heappush(sizes, -k)
        replies.append(reply)
    return tuple(replies)
