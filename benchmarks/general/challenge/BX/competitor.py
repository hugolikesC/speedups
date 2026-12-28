"""Online first-match maintenance with witnesses and skipped failure ranges."""


def _offer(a, start, need, budget):
    for j in range(start, len(a)):
        space, price = a[j]
        if space >= need and price <= budget:
            return j
    return len(a)


def _quotes(a, rule, writes):
    need, budget = rule
    n = len(a)
    hit = _offer(a, 0, need, budget)
    resume = hit + 1
    answer = hit if hit < n else -1
    out = [answer]
    for i, value in writes:
        a[i] = value
        # Every position strictly between hit and resume is known to fail.
        if i < resume:
            if value[0] >= need and value[1] <= budget:
                if i < hit:
                    resume, hit = hit, i
                    answer = i
                elif i > hit:
                    resume = i
            elif i == hit:
                hit = _offer(a, resume, need, budget)
                resume = hit + 1
                answer = hit if hit < n else -1
        out.append(answer)
    return tuple(out)


def _conflict(a, start, gap):
    for j in range(start, len(a) - 1):
        if a[j][1] + gap > a[j + 1][0]:
            return j
    return len(a)


def _rooms(a, gap, writes):
    n = len(a)
    hit = _conflict(a, 0, gap)
    edge = hit + 1
    lo = hi = -1
    answer = hit if hit < n else -1
    out = [answer]
    for i, value in writes:
        a[i] = value
        if i <= edge:
            previous = hit
            if i and a[i - 1][1] + gap > value[0]:
                hit = i - 1
            elif i + 1 < n and value[1] + gap > a[i + 1][0]:
                hit = i
            elif i >= hit:
                # Both changed pairs failed and the old winner was one of them.
                start = i + 1
                hit = _conflict(a, hi if lo <= start < hi else start, gap)
            edge = hit + 1
            answer = hit if hit < n else -1
            if hit < previous and i + 1 < previous:
                # The interval after the edited pairs and before the old
                # winner remains conflict-free. Keep just one such interval.
                lo, hi = i + 1, previous
        if hi >= i >= lo:
            hi = i - 1
        out.append(answer)
    return tuple(out)


def _next_sum(a, limit, start, stop, skips):
    # Saved disjoint negative intervals are nearest-first at the list end.
    while skips:
        left, right = skips[-1]
        for j in range(start, left):
            if a[j] + a[j + 1] + a[j + 2] > limit:
                return j
        skips.pop()
        start = right
    for j in range(start, stop):
        if a[j] + a[j + 1] + a[j + 2] > limit:
            return j
    return stop


def _quotas(a, limit, writes):
    n = len(a)
    stop = max(0, n - 2)
    skips = []
    hit = _next_sum(a, limit, 0, stop, skips)
    edge = hit + 2
    answer = hit if hit < stop else -1
    out = [answer]
    for i, value in writes:
        if i > edge:  # Beyond both the witness and every saved gap.
            a[i] = value
            out.append(answer)
            continue
        old = a[i]
        a[i] = value
        if value > old:
            # An increase can create an earlier hit but cannot lose one.
            if skips and i >= skips[-1][0] and i - 2 < skips[0][1]:
                skips.clear()
            if i < hit + 2:
                threshold = limit - value
                if i >= 2 and a[i - 2] + a[i - 1] > threshold:
                    earlier = i - 2
                elif i and i <= hit and i + 1 < n and a[i - 1] + a[i + 1] > threshold:
                    earlier = i - 1
                elif i < hit and a[i + 1] + a[i + 2] > threshold:
                    earlier = i
                else:
                    out.append(answer)
                    continue
                # This edit changed no window starting after i. The old
                # failed prefix therefore certifies the gap up to hit.
                if i + 1 < hit:
                    skips.append((i + 1, hit))
                hit = answer = earlier
        elif value < old and hit <= i < hit + 3 and hit < stop:
            # Decreasing a cell preserves all prior failures.
            if a[hit] + a[hit + 1] + a[hit + 2] <= limit:
                hit = _next_sum(a, limit, hit + 1, stop, skips)
                answer = hit if hit < stop else -1
                if hit + 2 > edge:
                    edge = hit + 2
        out.append(answer)
    return tuple(out)


def competitor(payload):
    kind, rule, initial, writes = payload
    a = list(initial)
    if kind == 'quote':
        return _quotes(a, rule, writes)
    if kind == 'room':
        return _rooms(a, rule, writes)
    if kind == 'quota':
        return _quotas(a, rule, writes)
    raise ValueError(kind)
