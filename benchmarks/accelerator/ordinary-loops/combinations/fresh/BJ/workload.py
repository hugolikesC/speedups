"""Find the longest gap in seconds between calls from one client application.

The two lists pair each client ID with a timestamp in seconds from the start
of a service log, in chronological order. Calls from other clients can fall
between two successive calls from the same client. Return zero when no client
calls twice or when every repeat occurs in the same second.
"""

from itertools import pairwise
from random import Random


def generate(seed, n):
    rng = Random(seed)
    clients = []
    seconds = []
    elapsed = 0
    for _ in range(n):
        if clients and rng.randrange(6) == 0:
            # A quick retry can share the timestamp of the previous call.
            client = clients[-1]
            elapsed += rng.randrange(3)
        else:
            # Frequent polling clients share the service with occasional users.
            client = rng.randrange(1, 13) if rng.randrange(4) else rng.randrange(100, 4100)
            elapsed += rng.randrange(5) if rng.randrange(40) else rng.randrange(30, 181)
        clients.append(client)
        seconds.append(elapsed)
    return clients, seconds


def total(clients, seconds):
    last = {}
    longest = 0
    for client, now in zip(clients, seconds):
        previous = last.get(client)
        if previous is not None:
            gap = now - previous
            if gap > longest:
                longest = gap
        last[client] = now
    return longest


def check(clients, seconds):
    """Sort by client and time so that successive calls become neighbours."""
    grouped = sorted(zip(clients, seconds))
    gaps = (end - start for (a, start), (b, end) in pairwise(grouped) if a == b)
    return max(gaps, default=0)
