"""Short searches in an office supply inventory export."""

from random import Random


_CODES = (b"-", b"A4", b"PEN", b"PAD", b"INK", b"TAPE", b"CLIP", b"FOLDER")
_WIDTHS = (32, 48, 64, 96)


def generate(seed, n, q):
    rng = Random(seed)
    data = bytearray(b"|")
    while len(data) < n:
        field = rng.choice(_CODES) + b"|"
        data.extend(field * rng.randrange(1, 5))

    words = tuple(b"|" + code + b"|" for code in _CODES)
    requests = []
    left = 0
    while len(requests) < q:
        width = min(n, rng.choice(_WIDTHS))
        if not requests or rng.randrange(6) == 0:
            left = rng.randrange(n - width + 1)
        else:
            left = min(n - width, max(0, left + rng.randrange(-16, 17)))
        count = min(q - len(requests), rng.randrange(2, 5))
        for word in rng.sample(words, count):
            requests.append((left, left + width, word))

    return bytes(data[:n]), tuple(requests)
