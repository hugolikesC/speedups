"""Rare matches ending at the very last byte of the first document.

Skipping a partial window can lose the only hit. Reusing an output bit or
carrying a partial match into the next file can add hits in later rows.
Long suffix chains, close alternatives and duplicate positions stress both
behaviours, including when a repetitive prefix prompts a change of matcher.
"""

from random import Random


def _suffixes(data, first, last):
    # Each alternative disagrees at its first byte, far from the final key.
    words = []
    for width in range(first, last + 1):
        term = data[-width:]
        words.extend((term, bytes([term[0] ^ 1]) + term[1:]))
    return tuple(words) + (words[0], words[-2])


def cases(seed):
    rng = Random(seed)

    def noise(size):
        return bytes(rng.randrange(32, 254) for _ in range(size))

    # Vary the end alignment. The longer controls share the entire prefix.
    prefix = noise(8190 + rng.randrange(3))
    first = prefix + b"\0"
    files = (first, prefix, b"", prefix + b"!", prefix + b"!!")
    yield files, _suffixes(first, 6, 73)

    # Every pair and triple of the run at the end occurs throughout the
    # data, but only the first file ever has four equal consecutive bytes.
    value = 2 * rng.randrange(16, 127)
    a, b = bytes([value]), bytes([value + 1])
    body = (a * 3 + b * 3) * 1600
    first = body + a * 4
    yield (first, body + a * 3, body, body + a), _suffixes(first, 5, 99)

    # Single bytes and both orders of a pair around the terminal zero.
    symbols = [bytes([i]) for i in range(1, 255) if i not in (10, 13)]
    rng.shuffle(symbols)
    ring = b"".join(symbols) * 40
    pairs = tuple(w for s in symbols for w in (s, s + b"\0", b"\0" + s))
    yield (ring + b"\0", ring, ring, b""), pairs + (b"\0", b"\xff", b"\0")

    # Other files retain both ends of every long suffix but change its middle.
    first = noise(1023) + b"\0"
    variants = []
    for pos in rng.sample(range(400, 624), 31):
        variants.append(first[:pos] + b"\xff" + first[pos + 1:])
    yield (first, *variants), _suffixes(first, 996, 1024)

    # Repeat a single complete rack label across output word boundaries.
    labels = [f"rack-{i:04d}".encode("ascii") for i in range(4096)]
    rng.shuffle(labels)
    target = labels[0]
    common = b" ".join(labels[1:501]) + b" "
    for index in (63, 64, 127, 128, 511, 1023, 2047, 4095):
        labels[index] = target
    yield (common + target,) + (common + target[:-1],) * 7, tuple(labels)

    # A tiny first file, followed by a tempting continuation across the cut.
    stem = noise(rng.randint(5, 7))
    first = stem + b"\0"
    rivals = tuple(bytes([i]) + first[1:] for i in range(32, 254))
    files = (first, b"!", b"", stem * 5000, stem * 2500)
    yield files, (first, first + b"!", *rivals, first)
