"""Range minima, maxima and sums from aligned blocks and two short tails."""

from itertools import accumulate


def _scan(values, left, right):
    if left == right:
        return None, None, 0
    if right == left + 1:
        value = values[left]
        return value, value, value
    part = values[left:right]
    return min(part), max(part), sum(part)


def _build(values, first, stop, shift, longest):
    if shift == 0:
        lows = highs = values[first:stop]
        sums = list(accumulate(lows, initial=0))
    else:
        size = 1 << shift
        lows, highs, sums = [], [], [0]
        for pos in range(first << shift, stop << shift, size):
            part = values[pos:pos + size]
            lows.append(min(part))
            highs.append(max(part))
            sums.append(sums[-1] + sum(part))

    levels = [(lows, highs, 1)]
    max_width = min(len(sums) - 1, longest >> shift)
    width = 1
    while 2 * width <= max_width:
        lows = [a if a < b else b for a, b in zip(lows, lows[width:])]
        highs = [a if a > b else b for a, b in zip(highs, highs[width:])]
        width *= 2
        levels.append((lows, highs, width))
    return sums, levels


def _indexed(values, pending, answers, start, stop, longest):
    span = stop - start
    queries = len(pending)
    # At most span / block_size cells per level, with at most bit_length levels.
    budget = span + 2 * queries
    shift = ((span * longest.bit_length() - 1) // budget).bit_length()
    if queries <= span:
        # Widen blocks for sparse requests, roughly with the square root of
        # the number of input positions per query.
        shift = max(shift, ((span // queries).bit_length() + 4) // 2)
    mask = (1 << shift) - 1
    base = (start + mask) >> shift
    sums, levels = _build(values, base, stop >> shift, shift, longest)

    for request in pending:
        left, right = request
        first = (left + mask) >> shift
        last = right >> shift
        count = last - first
        if count <= 0:
            answers[request] = _scan(values, left, right)
            continue

        a = first - base
        b = last - base
        total = sums[b] - sums[a]
        lows, highs, width = levels[count.bit_length() - 1]
        # The extreme blocks cover the entire interior and may overlap.
        end = b - width
        if (left | right) & mask:
            tail = values[left:first << shift] + values[last << shift:right]
            low = min(lows[a], lows[end], min(tail))
            high = max(highs[a], highs[end], max(tail))
            total += sum(tail)
        else:
            low = min(lows[a], lows[end])
            high = max(highs[a], highs[end])
        answers[request] = low, high, total


def solve(values, requests):
    if not requests:
        return ()
    if not values:
        return ((None, None, 0),) * len(requests)
    first = requests[0]
    if first == requests[-1] and requests.count(first) == len(requests):
        return (_scan(values, *first),) * len(requests)

    answers = dict.fromkeys(requests)
    pending = []
    start, stop, volume, longest = len(values), 0, 0, 0
    for request in answers:
        left, right = request
        length = right - left
        if length < 32:
            answers[request] = _scan(values, left, right)
        else:
            pending.append(request)
            volume += length
            if left < start:
                start = left
            if right > stop:
                stop = right
            if length > longest:
                longest = length

    if pending and volume > 2 * (stop - start):
        _indexed(values, pending, answers, start, stop, longest)
    else:
        for request in pending:
            answers[request] = _scan(values, *request)
    if len(answers) == len(requests):
        return tuple(answers.values())
    return tuple(map(answers.__getitem__, requests))
