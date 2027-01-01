from random import Random


def cases(seed):
    rng = Random(seed)

    # Empty collection, tiny files and literal punctuation in both directions.
    yield (), (b"aba", b"ab", b"ba", b"aba")
    yield (b"", b"a", b"ab", b"ba", b"abba", b"baab", b"a\nb", b"b\na"), (
        b"a", b"b", b"ab", b"ba", b"aba", b"bab", b"abba", b"baab", b"\n")
    yield (b".*.*.", b"*.*.*", b"[\x00]", b"]\x00[", b"\xff\r\n\xff"), (
        b".*", b"*.", b".*.", b"*.*", b"[\x00]", b"]\x00[", b"\r\n", b"\n\r")

    # Vary the length around powers of two. Break symmetry at one end,
    # reverse that edit, and separately flip a bit in the middle.
    for n in (2, 3, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65,
              127, 128, 129, 255, 256, 511, 512, 1023, 1024):
        mid = n // 2
        half = b"\x80" + rng.randbytes(mid - 1)
        pal = half + b"\n" * (n % 2) + half[::-1]
        front = b"\xff" + pal[1:]
        back = front[::-1]
        edit = pal[:mid] + bytes([pal[mid] ^ 1]) + pal[mid + 1:]
        gap = b"-" * rng.randint(1, 31)
        yield (pal, front + gap, gap + back, back + gap + front,
               pal + gap + pal, edit, pal[:-1], pal[1:]), (
            front, back, pal, half, half[::-1], edit, pal[:-1], pal[1:], pal)

    # Seams at the first, interior, middle and final byte boundaries.
    for split in (1, 13, 64, 126):
        half = b"{" + rng.randbytes(62)
        pal = half + b"\x00" + half[::-1]
        word = b"}" + pal[1:]
        left, right = word[:split], word[split:]
        yield (pal[:split], pal[split:], b"", left, right, right[::-1],
               left[::-1], b"~" * 257), (
            pal, word, word[::-1], left, right, half, half[::-1])

    # Alternating runs contain dense overlapping odd palindromes.
    run = b"ab" * 4099
    yield (b"!" + run + b"?", b"?" + run[::-1] + b"!"), (
        b"!a", b"a!", b"?b", b"b?", b"aba", b"bab", run[:1024],
        run[1:1025], run[:1023], run[1:1024], b"ab" * 511 + b"ba", b"aba")

    # The two 1024-byte windows in this palindrome overlap by 1023 bytes.
    half = b"\xfe\x00" + rng.randbytes(510)
    both = half + b"\n" + half[::-1]
    a, b = both[:-1], both[1:]
    yield (both, a, b, both[1:-1], b"." * 7175 + both), (
        a, b, both[1:-1], half, half[::-1], b, a)

    # A single byte at the extremes of the file list, then every byte
    # in both orders with the first and last positions trimmed.
    yield (b"\x00",) + (b"",) * 62 + (b"\x00",), (b"\x00",)
    ramp = bytes(range(256))
    yield (ramp, ramp[::-1], ramp[1:], ramp[:-1], ramp[1:-1]), tuple(
        bytes([v]) for v in reversed(ramp))

    # The forward pattern starts and ends the file. Its reverse differs
    # in the interior only, with identical first and last 511 bytes.
    side = ramp + ramp[:-1]
    forward = side + b"XY" + side[::-1]
    reverse = forward[::-1]
    gap = b"\xff" * 6152
    yield (forward + gap + forward, reverse + gap + reverse), (
        forward, reverse, forward[1:], reverse[:-1], forward)

    # Distinct reversal pairs across the full term list. Then duplicate
    # one palindrome at both ends of every group of 64 terms.
    words = tuple(bytes((tag, x, 255 - x, tag))
                  for tag in rng.sample(range(256), 128) for x in (0, 255))
    files = tuple(words[i] + b"\n" + words[255 - i] for i in range(0, 256, 4))
    # Also truncate just before and just after a full group.
    for count in (63, 65):
        yield files[:-1], words[1:count] + (words[0],)
    yield files, words
    marker = b"z\x00z"
    yield (marker,) + files[1:-1] + (marker,), tuple(
        marker if i % 64 in (0, 63) else term for i, term in enumerate(words))
