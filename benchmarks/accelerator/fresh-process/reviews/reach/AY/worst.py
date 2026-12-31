"""A build graph with local artifacts and a common validation stage."""


def example(n):
    if not 1 <= n <= 4096:
        raise ValueError("Expected a size from 1 to 4096")
    k = max(2, min(n, 512))
    hub = 4 * k
    # Each job triggers its own publisher as well as the shared validator.
    jobs = tuple((k + i, hub) for i in range(k))
    publishers = tuple((2 * k + i, 3 * k + i) for i in range(k))
    artifacts = ((),) * (2 * k)
    validation = (tuple(range(hub + 1, hub + n)),) + ((),) * (n - 1)
    graph = jobs + publishers + artifacts + validation

    # Check the job's own report and the neighboring job's log.
    requests = tuple((i, target) for i in range(k)
                     for target in (2 * k + i, 3 * k + (i + 1) % k))
    return graph, requests
