"""Skip unchanged spans up to the next change of transition rule."""

from bisect import bisect_left, bisect_right
from itertools import accumulate


def _changes(xor, n):
    """Return ordered differing byte positions with an exclusive end marker."""
    # A full integer mask per edit is cheap only for a few edits.
    limit = n // 16
    bits = xor.bit_count()
    if bits > 8 * limit:
        return None
    indices = []
    if bits <= 24:
        while xor:
            i = n - ((xor.bit_length() + 7) >> 3)
            indices.append(i)
            xor &= (1 << ((n - i - 1) * 8)) - 1
        if len(indices) > limit:
            return None
    else:
        flags = xor.to_bytes(n, "big").translate(b"\0" + b"\1" * 255)
        if flags.count(1) > limit:
            return None
        i = flags.find(1)
        while i >= 0:
            indices.append(i)
            i = flags.find(1, i + 1)
    indices.append(n)
    return indices


def _queue_plain(data):
    backlog = total = 0
    for job in data:
        backlog -= job >> 4
        if backlog < 0:
            backlog = 0
        total += backlog
        backlog += (job & 15) + 1
    return total, backlog


def _balances(data, layout):
    """Try all unreflected queue prefix balances in parallel."""
    n = len(data)
    if n < 64:
        return _queue_plain(data)
    # Use a base larger than the largest possible sum of all waiting times.
    width = ((8 * n * (n - 1) + 1).bit_length() + 7) // 8
    if width > 4:
        return _queue_plain(data)
    bits = width * 8
    modulus = (1 << bits) - 1
    bias = 1 << (bits - 1)
    if not layout or layout[0] != n:
        ones = int.from_bytes((bytes(width - 1) + b"\1") * n, "big")
        mask = ones * 15
        offset = (ones >> bits) | (bias << (bits * (n - 1)))
        layout[:] = n, bytearray(n * width), mask, mask >> bits, offset, ones << (bits - 1)
    _, lanes, services, gaps, offset, signs = layout
    lanes[width - 1::width] = data
    raw = int.from_bytes(lanes, "big")
    # First lane is the bias. Later increments are previous service - gap.
    x = offset + ((raw & services) >> bits) - ((raw >> 4) & gaps)
    balances, last = divmod(x << bits, modulus)
    if balances & signs == signs:
        return (balances ^ signs) % modulus, last - bias + (data[-1] & 15) + 1
    return _queue_plain(data)


def _minima(slack):
    """Tree of minima over consecutive groups of 16 reference jobs."""
    n = len(slack)
    size = 1 << ((n - 1) >> 4).bit_length()
    tree = [n * 16 + 1] * (2 * size)
    for i in range(0, n, 16):
        tree[size + (i >> 4)] = min(slack[i:i + 16])
    for node in range(size - 1, 0, -1):
        tree[node] = min(tree[2 * node], tree[2 * node + 1])
    return tree


def _next_group(tree, i, threshold, stop):
    """At aligned i, skip groups with no slack below threshold."""
    size = len(tree) >> 1
    node = size + (i >> 4)
    while True:
        while not node & 1:
            node >>= 1
        if tree[node] < threshold:
            while node < size:
                node <<= 1
                if tree[node] >= threshold:
                    node += 1
            return min(stop, (node - size) << 4)
        node += 1
        if node & (node - 1) == 0:
            return stop


def _queue_index(base):
    slack = []
    total = final = 0
    for job in base:
        v = final - (job >> 4)
        slack.append(v)
        if v < 0:
            v = 0
        total += v
        final = v + (job & 15) + 1
    tree = None

    def repair(data, edits):
        nonlocal tree
        answer, delta = total, 0
        for t in range(len(edits) - 1):
            i = edits[t]
            old, new = base[i], data[i]
            v = slack[i]
            u = v + delta + (old >> 4) - (new >> 4)
            delta = (u if u > 0 else 0) - (v if v > 0 else 0)
            answer += delta
            delta += (new & 15) - (old & 15)
            i += 1
            stop = edits[t + 1]
            while delta and i < stop:
                # A group with sufficient slack carries delta unchanged.
                if (i & 15 == 0 and stop - i >= 32
                        and (tree is not None or i - edits[t] >= 16)):
                    if tree is None:
                        tree = _minima(slack)
                    end = _next_group(tree, i, max(0, -delta), stop)
                    answer += (end - i) * delta
                    i = end
                    if i == stop:
                        break
                v = slack[i]
                if v < 0:
                    delta = max(0, v + delta)
                elif v + delta < 0:
                    delta = -v
                answer += delta
                i += 1
        return answer, final + delta

    return (total, final), repair


def _wrap_plain(data):
    column = breaks = 0
    for w in data:
        if w and column and column + w < 72:
            column += w + 1
        else:
            if not w or column:
                breaks += 1
            column = w
    return breaks, column


def _wrap_index(base):
    n = len(base)
    # Charge an extra space for the first word too, giving budget 73.
    # Zero is a mandatory break. Charges above 73 never fit on a used line.
    weights = b"\xff" + bytes(range(2, 256)) + b"\xff"
    prefix = list(accumulate(base.translate(weights), initial=0))
    events = []
    starts = [0]
    i = 0
    while i < n:
        if not base[i]:
            events.append(i)
            i += 1
        else:
            # The first word always fits on an empty line.
            if base[i] <= 72:
                i = bisect_right(prefix, prefix[i] + 73, i + 1, min(n + 1, i + 38)) - 1
            else:
                i += 1
            if i == n:
                break
            events.append(i)
            if not base[i]:
                i += 1
        starts.append(i)
    end = prefix[n] - prefix[starts[-1]]
    final = base[-1] if base[-1] > 72 else max(0, end - 1)
    total = len(events)

    ordinal = {j: b for b, j in enumerate(events, 1)}

    def repair(data, edits):
        answer = total
        t = 0
        while edits[t] < n:
            i = edits[t]
            before = bisect_left(events, i)
            charge = prefix[i] - prefix[starts[before]]
            while True:
                w = data[i]
                if not w:
                    charge = 0
                    answer += 1
                elif charge and charge + w + 1 > 73:
                    charge = w + 1
                    answer += 1
                else:
                    charge += w + 1
                t += 1
                i += 1
                stop = edits[t]
                # Jump from line end to line end until an edit or a shared
                # break. An unchanged break fixes the following state.
                while i < stop:
                    if charge <= 73 and prefix[stop] - prefix[i] + charge <= 73:
                        charge += prefix[stop] - prefix[i]
                        i = stop
                        break
                    j = bisect_right(prefix, prefix[i] + 73 - charge,
                                     i + 1, min(i + 38, stop + 1)) - 1
                    w = data[j]
                    if not w or charge or j > i:
                        answer += 1
                    after = ordinal.get(j)
                    if after is not None:
                        answer -= after - before
                        break
                    charge = w + 1 if w else 0
                    i = j + 1
                if i != stop:
                    break
                if stop == n:
                    return answer - (total - before), max(0, charge - 1)
        return answer, final

    return (total, final), repair


def _emit(out, color, length):
    if length >= 255:
        blocks, length = divmod(length, 255)
        out.extend(bytes((255, color)) * blocks)
    if length:
        out.append(length)
        out.append(color)


def _pack_plain(data):
    out = bytearray()
    color = count = 0
    for x in data:
        if x == color and count < 255:
            count += 1
        else:
            if count:
                out.append(count)
                out.append(color)
            color, count = x, 1
    if count:
        out.append(count)
        out.append(color)
    return bytes(out)


def _pack_index(base):
    n = len(base)
    starts, offsets = [0], [0]
    out = bytearray()
    color = base[0]
    for i, x in enumerate(base):
        if x != color:
            _emit(out, color, i - starts[-1])
            starts.append(i)
            offsets.append(len(out))
            color = x
    _emit(out, color, n - starts[-1])
    starts.append(n)
    offsets.append(len(out))
    encoded = bytes(out)

    def repair(data, edits):
        result = bytearray()
        cut = t = 0
        while edits[t] < n:
            i = edits[t]
            # Keep the entire left neighbor available for a possible merge.
            left = max(0, bisect_left(starts, i) - 1)
            result.extend(encoded[cut:offsets[left]])
            color, count = base[starts[left]], i - starts[left]
            while True:
                x = data[i]
                if x != color:
                    _emit(result, color, count)
                    color, count = x, 0
                count += 1
                i += 1
                t += 1
                stop = edits[t]
                if i < stop:
                    right = bisect_right(starts, i)
                    end = min(stop, starts[right])
                    x = base[i]
                    if x != color:
                        _emit(result, color, count)
                        color, count = x, 0
                    count += end - i
                    i = end
                    if i < stop:
                        # A change of color between two unchanged pixels.
                        _emit(result, color, count)
                        cut = offsets[right]
                        break
                if i == n:
                    _emit(result, color, count)
                    return bytes(result)
        result.extend(encoded[cut:])
        return bytes(result)

    return encoded, repair


def improved(payload):
    tag, streams = payload
    if tag == "queue":
        layout = []

        def single(data):
            return _balances(data, layout)

        prepare = _queue_index
    elif tag == "wrap":
        single, prepare = _wrap_plain, _wrap_index
    elif tag == "pack":
        single, prepare = _pack_plain, _pack_index
    else:
        raise ValueError(tag)

    answers = dict.fromkeys(streams)
    groups = {}
    for data in answers:
        if len(data) < 32:
            answers[data] = single(data)
        else:
            groups.setdefault(len(data), []).append(data)
    for n, group in groups.items():
        if len(group) == 1:
            answers[group[0]] = single(group[0])
            continue
        # Hold one working reference and one recent alternative. An unrelated
        # first stream need not prevent a later cluster from sharing work.
        base = None
        candidate = group[0]
        pending = int.from_bytes(candidate, "big")
        for data in group[1:]:
            value = int.from_bytes(data, "big")
            if base is not None:
                edits = _changes(anchor ^ value, n)
                if edits is not None:
                    answers[data] = repair(data, edits)
                    continue
            if candidate is not None:
                edits = _changes(pending ^ value, n)
                if edits is not None:
                    base, anchor = candidate, pending
                    answers[base], repair = prepare(base)
                    answers[data] = repair(data, edits)
                    candidate = None
                    continue
                answers[candidate] = single(candidate)
            candidate, pending = data, value
        if candidate is not None:
            answers[candidate] = single(candidate)
    return tuple(answers[data] for data in streams)
