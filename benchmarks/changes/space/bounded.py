"""Bounded LRU dependency index for complete edit streams."""
from collections import OrderedDict


def _charge(value):
    # Logical payload units are independent of Python container sizes.
    if type(value) is str:
        return 4 * len(value)
    if type(value) is bytes:
        return len(value)
    if type(value) is int:
        return 1 + (value.bit_length() + 7) // 8
    return 1  # bool or None


def run(evaluate, initial, frames, *, entries=128, edges=1024, units=524288):
    """Return a lazy iterator. Budgets apply to cached results, not live state."""
    if any(type(n) is not int or n < 0 for n in (entries, edges, units)):
        raise ValueError("expected nonnegative integer budgets")
    state = initial.copy()
    del initial  # Do not pin removed initial values until stream exhaustion.
    cache = OrderedDict()
    users = {}
    links = payload = removed = 0

    # cache[request] holds (answer, positions, weight). Each positions[field]
    # names one slot in the dense list of requests that read this field.
    def forget(request):
        nonlocal links, payload
        _, positions, weight = cache.pop(request)
        links -= len(positions)
        payload -= weight
        for field, pos in positions.items():
            group = users[field][1]
            tail = group.pop()
            if pos < len(group):
                # Fill the hole with the last request and repair its slot.
                group[pos] = tail
                cache[tail][1][field] = pos
            if not group:
                del users[field]

    def answer(request):
        nonlocal links, payload
        hit = cache.get(request)
        if hit is not None:
            cache.move_to_end(request)
            return hit[0]
        weight = 4 * len(request)
        if not entries or weight > units:
            return evaluate(request, state.get)
        reads = set()

        def read(field):
            nonlocal reads, weight
            if reads is not None and field not in reads:
                weight += 4 * len(field)
                if len(reads) == edges or weight > units:
                    reads = None  # Discard the trace and continue without recording.
                else:
                    reads.add(field)
            return state.get(field)

        value = evaluate(request, read)
        weight += _charge(value)
        if reads is None or weight > units:
            return value
        while len(cache) >= entries or links + len(reads) > edges or payload + weight > units:
            forget(next(iter(cache)))
        positions = {}
        for field in reads:
            bucket = users.get(field)
            if bucket is None:
                users[field] = bucket = field, []
            canonical, group = bucket
            positions[canonical] = len(group)
            group.append(request)
        cache[request] = value, positions, weight
        links += len(positions)
        payload += weight
        return value

    def apply(frame):
        nonlocal state, removed
        delta, requests = frame
        for field, value in delta.items():
            if state.get(field) == value:
                continue
            if value is None:
                del state[field]
                removed += 1
            else:
                state[field] = value
            while field in users:
                forget(users[field][1][-1])
        # Avoid copying small tables on every short-lived edit. During a large
        # drain defer compaction until a smaller copy can hold the live state.
        if removed >= 64 and removed > 3 * len(state):
            state = state.copy()
            removed = 0
        return [answer(k) for k in requests]

    # Local frame references in apply expire before the next suspension.
    yield from map(apply, frames)
