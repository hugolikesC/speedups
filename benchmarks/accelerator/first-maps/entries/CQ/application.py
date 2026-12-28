"""Turn scanned garden tool labels into compact inventory records."""


_FAMILIES = ("RK", "SP", "TW", "PR", "FK", "HS", "BR", "WB")


def label():
    return "Garden tool inventory label normalization"


def unique(seed, n):
    labels = []
    for i in range(n):
        # A walk over ten-digit references. The step is coprime to 10**10.
        ref = (seed * 41_003 + i * 1_048_579) % 10_000_000_000
        digits = f"{ref:010d}"
        family = _FAMILIES[(seed + i) % len(_FAMILIES)]
        # Each reader supplies a short run. Some report letters for digits.
        style = seed + i // 8
        separator = "-/ "[style % 3]
        if style % 5 == 0:
            digits = digits.replace("0", "O")
        if style % 7 < 2:
            digits = digits.replace("1", "I")
        text = separator.join((family, digits[:2], digits[2:4], digits[4:]))
        labels.append(text.lower() if style % 2 else text)
    return tuple(labels)


def convert(item):
    compact = item.upper().replace("-", "").replace("/", "").replace(" ", "")
    # No family code contains O or I, so these are unambiguous scan errors.
    return compact.replace("O", "0").replace("I", "1").encode("ascii")


def fast(items):
    n = len(items)
    if not n:
        return ()
    if n == 1 or (items[0] == items[-1] and items.count(items[0]) == n):
        return (convert(items[0]),) * n

    # A repeated sample suggests that reducing the packed buffer may pay.
    # Require at least a halving before also paying to expand the results.
    source = items
    grouped = False
    if n >= 64:
        probe = items[:16] + items[16::(n + 31) // 32]
        if len(set(probe)) < len(probe):
            distinct = dict.fromkeys(items)
            if 2 * len(distinct) <= n:
                source = distinct
                grouped = True

    # Newline is outside the label alphabet and survives the translation.
    packed = "\n".join(source).encode("ascii")
    fold = bytes.maketrans(b"abcdefghijklmnopqrstuvwxyzIO",
                           b"ABCDEFGH1JKLMN0PQRSTUVWXYZ10")
    records = packed.translate(fold, b"-/ ").split(b"\n")
    if not grouped:
        return tuple(records)
    lookup = dict(zip(source, records))
    return tuple(map(lookup.__getitem__, items))
