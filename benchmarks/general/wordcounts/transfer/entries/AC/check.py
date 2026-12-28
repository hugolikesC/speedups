"""Small deterministic comparisons against an independent byte scanner."""

from random import Random
from candidate import make


def oracle(ids, doc):
    counts = [0] * len(ids)
    start = None
    for i, byte in enumerate(doc + b'\0'):
        if 65 <= byte <= 90 or 97 <= byte <= 122 or byte == 95 or 48 <= byte <= 57:
            if start is None:
                start = i
        elif start is not None:
            if not 48 <= doc[start] <= 57:
                key = ids.get(doc[start:i])
                if key is not None:
                    counts[key] += 1
            start = None
    return tuple(sorted(range(len(ids)), key=lambda j: (-counts[j], j)))


def verify(reply, expected, context):
    if (type(reply) is not tuple or any(type(i) is not int for i in reply)
            or reply != expected):
        raise AssertionError((context, expected, reply))


def check(name, vocabulary, documents):
    ids = {word: i for i, word in enumerate(vocabulary)}
    queries = [(k, make(vocabulary, k)) for k in sorted({1, min(7, len(ids)), len(ids)})]
    other = make(vocabulary[::-1], 1)
    reverse = {word: j for j, word in enumerate(vocabulary[::-1])}
    saved = []
    for step, doc in enumerate(documents, 1):
        expected = oracle(ids, doc)
        for k, rank in queries:
            saved.append((rank(doc), expected[:k], (name, step, k)))
            verify(*saved[-1])
        # Advance a different ranking through a different document sequence.
        if step % 3 == 1:
            peer = doc[1:] if step % 2 else doc
            saved.append((other(peer), oracle(reverse, peer)[:1], (name, step, "peer")))
            verify(*saved[-1])
    for entry in saved:
        verify(*entry)
    print(name, step, "snapshots,", len(saved), "replies checked twice")


def small():
    yield b''
    yield b'9foo _foo foo3 foo'
    yield b'foo foo Foo FOO 0foo foo3 a1 7_ _ 1_9'
    for b in range(256):
        yield b'a' + bytes([b]) + b'a 9foo\xfffoo'
    rng = Random(1)
    for _ in range(48):
        yield rng.randbytes(rng.randrange(192))
    yield b''


def seams(long_word):
    pad = b'.' * 2049
    for split in (1, 128, 4095, len(long_word) - 1):
        for middle in (b'', b'9', b' ', b'\r\n', b'\xff', b''):
            yield pad + long_word[:split] + middle + long_word[split:] + pad
    for prefix in (b'', b'8', b'8\n', b'8', b''):
        yield prefix + long_word
    for size in (127, 128, 129, 511, 512, 2047, 2048, 4096):
        for join in (b' ', b'', b'\0'):
            yield b'.' * size + b'7' + join + b'foo' + pad
    yield b''
    yield b'foo ' * 2000
    yield b'foo ' * 2000


def shifts(terms):
    paragraphs = [b'\n'.join([term + b' = foo'] * (2 + i % 9))
                  for i, term in enumerate(terms)]
    for sep in (b'\n\n', b'\r\n\r\n', b'\n', b'\r'):
        parts = [p.replace(b'\n', sep[:len(sep) // 2] or sep) for p in paragraphs]
        shifted = parts[37:] + parts[:37]
        yield sep.join(parts)
        yield sep.join(shifted)
        yield sep.join([parts[7]] * 9 + shifted + [parts[3]] * 4)
        yield sep.join(shifted[::-1] + [parts[7]] * 3)
        yield sep.join(parts)
    for pad in (b'foo ', b'.'):
        # Removing the leading ties at once can exhaust the spare leaders.
        base = pad * 2500
        for start in (0, 41, 80, 10, 128, 0):
            yield base + b' '.join(terms[start:]) + base
    rng = Random(2)
    doc = b'\n\n'.join(paragraphs)
    for _ in range(60):
        i = rng.randrange(len(doc) + 1)
        patch = rng.choice((b'', b'\n', b'\r\n\r\n', b'9', rng.randbytes(13),
                            b' ' + rng.choice(terms) + b' '))
        doc = doc[:i] + patch + doc[i + rng.randrange(16):]
        yield doc


def hostile(terms):
    rng = Random(1)
    for i in range(12):
        salt = str(i).encode()
        yield b'\n'.join(rng.choice(terms) + b' unknown' + salt + b'_' + str(j).encode()
                         for j in range(260))
        yield b' '.join(rng.choice(terms) for _ in range(700))
    yield b''


def main():
    tiny = (b'foo', b'FOO', b'Foo', b'_foo', b'foo3', b'_', b'a1', b'a', b'aa')
    check("small", tiny, small())
    check("singleton", (b'foo',), (b'', b'foo', b'foo', b'9foo', b''))
    long_word = b'a' * 8201
    check("seams", tiny + (long_word, b'a' * 4095, b'a' * 4106), seams(long_word))
    terms = tuple(b'entry' + str(i).encode() for i in range(128))
    check("shifted groups", terms + tiny, shifts(terms))
    check("hostile rewrites", terms, hostile(terms))


if __name__ == "__main__":
    main()
