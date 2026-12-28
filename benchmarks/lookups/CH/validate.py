"""Independent linear scans for first-minimum queries."""


def _scan(spec, requests):
    replies = []
    saw_tie = False
    for request in requests:
        reply = []
        for left, right in request:
            if left == right:
                reply.append((None, None))
                continue

            best, first = spec[left], left
            tied = False
            for i in range(left + 1, right):
                value = spec[i]
                if value < best:
                    best, first, tied = value, i, False
                elif value == best:
                    tied = True
            # A smaller value can erase a tie at an earlier prefix.
            saw_tie = saw_tie or tied
            reply.append((best, first))
        replies.append(tuple(reply))
    return replies, saw_tie


def reference(spec, requests):
    """Return exact replies for any valid input, without workload limits."""
    replies, _ = _scan(spec, requests)
    return replies


def validate(sample):
    """Return reference replies or raise ValueError for an invalid workload."""
    if type(sample) is not tuple or len(sample) != 2:
        raise ValueError("expected a (spec, requests) tuple")
    spec, requests = sample
    if type(spec) is not tuple or not 1024 <= len(spec) <= 16384:
        raise ValueError("spec must be a tuple of 1024 to 16384 items")
    n = len(spec)
    for i, value in enumerate(spec):
        if type(value) is not int or not -10**9 <= value <= 10**9:
            raise ValueError(f"invalid integer at spec[{i}]")
    if type(requests) is not list or not 64 <= len(requests) <= 100:
        raise ValueError("expected a list of 64 to 100 requests")

    total = 0
    saw_empty = False
    for i, request in enumerate(requests):
        if type(request) is not tuple or len(request) > 80:
            raise ValueError(f"requests[{i}] must be a tuple of at most 80 intervals")
        for j, pair in enumerate(request):
            if type(pair) is not tuple or len(pair) != 2:
                raise ValueError(f"expected a pair at requests[{i}][{j}]")
            left, right = pair
            if type(left) is not int or type(right) is not int or not 0 <= left <= right <= n:
                raise ValueError(f"invalid endpoints at requests[{i}][{j}]")
            total += right - left
            saw_empty = saw_empty or left == right

    # The positive length floor also guarantees a nonempty interval.
    if not 100_000 <= total <= 5_000_000:
        raise ValueError("total interval length must be within 100000 to 5000000")
    if not saw_empty:
        raise ValueError("missing empty interval")
    replies, saw_tie = _scan(spec, requests)
    if not saw_tie:
        raise ValueError("no queried interval has a repeated minimum")
    return replies
