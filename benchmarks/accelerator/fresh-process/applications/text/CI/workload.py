"""Literal searches in a plain-text collection of breakfast recipes."""

from random import Random


_FRUIT = (b"banana", b"pear", b"apple", b"mango", b"peach", b"kiwi")
_BASE = (b"yogurt", b"oatmeal", b"muesli", b"rice pudding")
_EXTRA = (b"chopped dates", b"raisins", b"blueberries", b"raspberries")
_TOP = (b"coconut", b"almonds", b"toasted oats", b"pumpkin seeds")
_COMMON = (b"the", b"and", b"with", b"a", b"of", b"in", b"to")
_TERMS = _FRUIT + _BASE + _EXTRA + _TOP + (b"ana", b"bowl", b"slice")


def _document(rng, n):
    book = bytearray()
    while len(book) < n:
        fruit = rng.choice(_FRUIT)
        base = rng.choice(_BASE)
        extra = rng.choice(_EXTRA)
        topping = rng.choice(_TOP)
        book.extend(b"%s and %s\n" % (fruit.capitalize(), base))
        if rng.randrange(2):
            book.extend(b"Mix the sliced %s and %s into a bowl of %s. "
                        % (fruit, extra, base))
        else:
            book.extend(b"Put the %s in a bowl. Add the sliced %s and %s. "
                        % (base, fruit, extra))
        book.extend(b"Top with %s and serve.\n\n" % topping)
    return bytes(book[:n])


def generate(seed, n, q):
    rng = Random(seed)
    data = _document(rng, n)
    requests = []
    for _ in range(q):
        view = rng.randrange(10)
        if view < 7:
            left = rng.randrange(n // 4 + 1)
            right = n - rng.randrange(n // 4 + 1)
        elif view == 7:
            left, right = 0, n
        else:
            left = rng.randrange(n + 1)
            right = left + rng.randrange(min(320, n - left) + 1)

        query = rng.randrange(10)
        if query < 7:
            word = rng.choice(_COMMON)
        elif query < 9:
            word = rng.choice(_TERMS)
        else:
            size = rng.randrange(1, min(64, n) + 1)
            offset = rng.randrange(n - size + 1)
            word = data[offset:offset + size]
        requests.append((left, right, word))
    return data, tuple(requests)
