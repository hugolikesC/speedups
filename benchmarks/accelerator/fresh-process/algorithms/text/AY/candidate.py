"""Count overlapping byte words by subtracting counts at two endpoints."""


def _machine(ids):
    # Limit trie growth for many long words. The stored part is a suffix,
    # so its last byte is always the last byte of the proposed full match.
    width = max(4, 8192 // len(ids))
    edges = [{}]
    terminals = {}
    for word, slot in ids.items():
        state = 0
        for byte in word[-width:]:
            child = edges[state].get(byte)
            if child is None:
                child = len(edges)
                edges[state][byte] = child
                edges.append({})
            state = child
        # Equal suffix and length need just one exact dictionary lookup.
        tag = slot if len(word) <= width else -len(word)
        terminals.setdefault(state, set()).add(tag)

    failure = [0] * len(edges)
    output = [None] * len(edges)
    queue = list(edges[0].values())
    for state in queue:
        suffix = failure[state]
        link = output[suffix]
        for tag in terminals.get(state, ()):
            link = tag, link
        output[state] = link
        for byte, child in edges[state].items():
            fallback = suffix
            while fallback and byte not in edges[fallback]:
                fallback = failure[fallback]
            failure[child] = edges[fallback].get(byte, 0)
            queue.append(child)
    return edges, failure, output, width


def _scan(data, start, covered, ids, events, answers):
    edges, failure, output, width = _machine(ids)
    longest = max(map(len, ids))
    exact = width >= longest
    root = [edges[0].get(byte, 0) for byte in range(256)]
    totals = [0] * len(ids)
    repeated = {}
    state = 0
    segment_start = start
    for stop in sorted(events):
        # Beyond the farthest open right endpoint, the next request cannot
        # start before stop - longest + 1. Earlier totals cancel on subtraction.
        if stop > covered and stop - start >= longest:
            state = 0
            segment_start = start = stop - longest + 1
        combine = exact and stop - start >= 8
        for pos in range(start, stop):
            byte = data[pos]
            while state and byte not in edges[state]:
                state = failure[state]
            state = edges[state][byte] if state else root[byte]
            link = output[state]
            if not link:
                continue
            # A complete state always emits the same chain. No request reads
            # a counter between endpoints. Truncated suffixes need the bytes.
            if combine and link[1]:
                repeated[state] = repeated.get(state, 0) + 1
                continue
            while link:
                slot, link = link
                if slot < 0:
                    end = pos + 1
                    if end + slot < segment_start:
                        continue
                    slot = ids.get(data[end + slot:end])
                    if slot is None:
                        continue
                totals[slot] += 1

        if repeated:
            for node, visits in repeated.items():
                link = output[node]
                while link:
                    slot, link = link
                    totals[slot] += visits
            repeated.clear()

        for request, slot in events[stop]:
            # Zero becomes the lower count, then upper minus lower.
            answers[request] = totals[slot] - answers[request]
            if request[1] > covered:
                covered = request[1]
        start = stop


def _local(data, left, right, word):
    """Return an exact local count or leave a dense search for the machine."""
    # An overlap would require a second occurrence of the initial byte.
    if len(word) == 1 or word.find(word[:1], 1) < 0:
        return data.count(word, left, right)
    for hits in range(4):
        pos = data.find(word, left, right)
        if pos < 0:
            return hits
        left = pos + 1
    return None


def solve(data, requests):
    """Count overlapping matches wholly inside each half-open window."""
    if not requests:
        return ()
    answers = dict.fromkeys(requests, 0)
    # Allow more native searching for sparse requests on a large document.
    local_limit = max(1024, 8 * len(data) // len(answers))
    ids = {}
    events = {}
    first = len(data)
    covered = 0
    for request in answers:
        left, right, word = request
        lower = left + len(word) - 1
        if lower >= right:
            continue
        if lower + 1 == right:
            answers[request] = int(data.startswith(word, left))
            continue
        if right - left <= local_limit:
            count = _local(data, left, right, word)
            if count is not None:
                answers[request] = count
                continue

        slot = ids.setdefault(word, len(ids))
        first = min(first, left)
        entry = request, slot
        if left:
            events.setdefault(lower, []).append(entry)
        elif right > covered:
            covered = right
        events.setdefault(right, []).append(entry)

    if ids:
        _scan(data, first, covered, ids, events, answers)
    return tuple(map(answers.__getitem__, requests))
