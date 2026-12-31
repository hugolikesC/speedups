"""Build event capture with searches for specific jobs and log fragments."""

from random import Random


def generate(seed, n, q):
    rng = Random(seed)
    stages = (b"compile", b"link", b"test", b"package")
    targets = (b"renderer", b"ui", b"layout", b"font-loader", b"scene", b"editor")
    states = (b"ok", b"ok", b"ok", b"ok", b"retry", b"warning")
    first = rng.randrange(1000000, 8000000)
    elapsed = 0
    log = bytearray()
    events = []
    while len(log) < n:
        elapsed += rng.randrange(1, 150)
        header = b"%06dms [w%02d] %s " % (
            elapsed, rng.randrange(1, 13), rng.choice(stages))
        job = b"job=%d" % (first + len(events))
        details = b" target=%s result=%s duration=%dms" % (
            rng.choice(targets), rng.choice(states), rng.randrange(1, 5000))
        events.append((header, job, details))
        log.extend(header + job + details + b"\n")

    requests = []
    for _ in range(q):
        if rng.randrange(4) == 0:
            left, right = 0, n
        else:
            left, right = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))

        mode = rng.randrange(20)
        if mode == 0:
            word = rng.choice((b"0", b"00", b"w", b"ms", b"test", b"link",
                               b"retry", b"warning"))
        elif mode == 1:
            word = b"job=%d" % (first + len(events) + rng.randrange(50000))
        else:
            # A copied excerpt retains the job identifier and part of either side.
            header, job, details = rng.choice(events)
            start = rng.randrange(len(header) + 1)
            text = header[start:] + job
            stop = rng.randrange(min(len(details), 64 - len(text)) + 1)
            word = text + details[:stop]
        requests.append((left, right, word))
    return bytes(log[:n]), tuple(requests)
