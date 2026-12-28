"""Strict checks for generated top-k samples and a full-sort reference."""


def reference(spec, requests):
    """Return all replies for a valid stream, without generator size limits."""
    initial, k = spec
    scores = list(initial)
    ids = range(len(scores))
    replies = []
    for batch in requests:
        for item, score in batch:
            scores[item] = score
        # Reverse sorting is stable, so equal scores keep ascending ID order.
        order = sorted(ids, key=scores.__getitem__, reverse=True)
        replies.append(tuple(order[:k]))
    return replies


def _pair(value, name):
    if type(value) is not tuple or len(value) != 2:
        raise ValueError(f"{name} must be a plain pair tuple")
    return value


def _check_score(score):
    if type(score) is not int or not -10**12 <= score <= 10**12:
        raise ValueError("score must be a plain integer in [-10**12, 10**12]")


def validate(sample):
    """Return reference replies, raising ValueError for invalid generated data."""
    spec, requests = _pair(sample, "sample")
    initial, k = _pair(spec, "spec")
    if type(initial) is not tuple or not 2048 <= len(initial) <= 12288:
        raise ValueError("initial must be a plain tuple of 2048..12288 scores")
    n = len(initial)
    if type(k) is not int or not 1 <= k <= min(n, 1024):
        raise ValueError("k must be a plain integer in [1, min(N, 1024)]")
    if type(requests) is not list or not 64 <= len(requests) <= 100:
        raise ValueError("requests must be a plain list of 64..100 batches")
    for score in initial:
        _check_score(score)

    scores = list(initial)
    tied = len(set(scores)) < n
    empty = changed = False
    total = 0
    for index, batch in enumerate(requests):
        if type(batch) is not tuple:
            raise ValueError(f"batch {index} must be a plain tuple")
        if not batch:
            empty = True
            continue
        total += len(batch)
        if total > 160_000:
            raise ValueError("more than 160000 updates")
        seen = set()
        for update in batch:
            item, score = _pair(update, "update")
            if type(item) is not int or not 0 <= item < n:
                raise ValueError(f"invalid ID in batch {index}")
            if item in seen:
                raise ValueError(f"repeated ID in batch {index}")
            seen.add(item)
            _check_score(score)
            if scores[item] != score:
                changed = True
                scores[item] = score
        # A transient equality inside a batch is invisible to the application.
        if not tied:
            tied = len(set(scores)) < n

    if not empty:
        raise ValueError("expected an empty batch")
    if not changed:
        raise ValueError("expected an update that changes a score")
    if not tied:
        raise ValueError("expected tied scores initially or after a batch")
    return reference(spec, requests)
