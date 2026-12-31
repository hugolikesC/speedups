"""File sizes and contiguous prefetch windows for a documentation reader."""


def build(docs):
    n = len(docs)
    values = tuple(min(len(body), 2**31 - 1) for _, body, _ in docs)
    folders = tuple(path.rpartition("/")[0] for path, _, _ in docs)

    # Preserve path order so link identifiers still refer to the right files.
    windows = {}
    for i, (_, _, links) in enumerate(docs):
        left = max(0, i - 8)
        right = min(n, i + 9)
        for target in links:
            if abs(target - i) > 32 or folders[target] != folders[i]:
                continue
            if target < left:
                left = target
            elif target >= right:
                right = target + 1
        windows[left, right] = None

    # Sample distinct requests in first-visit order, including both ends.
    requests = tuple(windows)
    if len(requests) > 1024:
        last = len(requests) - 1
        requests = tuple(requests[i * last // 1023] for i in range(1024))
    return values, requests
