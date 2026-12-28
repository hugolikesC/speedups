"""Per-plate coverage totals for successive uncompressed CMYK proofs."""

from random import Random


_BAND = 2048


def scan(data):
    """Return byte length and the four sample sums, starting at cyan."""
    return (len(data), sum(data[::4]), sum(data[1::4]),
            sum(data[2::4]), sum(data[3::4]))


def merge(a, b):
    """Realign the second fragment's planes according to the first length."""
    turn = -a[0] % 4
    tail = b[1:]
    c, m, y, k = tail[turn:] + tail[:turn]
    return a[0] + b[0], a[1] + c, a[2] + m, a[3] + y, a[4] + k


class _Proof:
    __slots__ = ("bands", "total")

    def __init__(self):
        self.bands = []
        self.total = (0, 0, 0, 0, 0)

    def apply(self, data):
        n = len(data)
        size, c, m, y, k = self.total
        if size != n:
            self.bands.clear()
            c = m = y = k = 0
            for start in range(0, n, _BAND):
                part = data[start:start + _BAND]
                amount = scan(part)
                self.bands.append((part, amount))
                c += amount[1]
                m += amount[2]
                y += amount[3]
                k += amount[4]
        else:
            # All bands start on a cyan sample. Subtraction and addition
            # change only the contribution of a replaced band.
            for j, (part, old) in enumerate(self.bands):
                start = j * _BAND
                if data.startswith(part, start):
                    continue
                part = data[start:start + _BAND]
                new = scan(part)
                self.bands[j] = part, new
                c += new[1] - old[1]
                m += new[2] - old[2]
                y += new[3] - old[3]
                k += new[4] - old[4]
        self.total = n, c, m, y, k
        return self.total


def special():
    return _Proof()


# Each row of a three-by-five digit is a three-bit mask.
_DIGITS = ((7, 5, 5, 5, 7), (2, 6, 2, 2, 7), (7, 1, 7, 4, 7),
           (7, 1, 7, 1, 7), (5, 5, 7, 1, 1), (7, 4, 7, 1, 7),
           (7, 4, 7, 5, 7), (7, 1, 1, 1, 1), (7, 5, 7, 5, 7),
           (7, 5, 7, 1, 7))
_PAPER = b"\x00\x00\x00\x00"
_BLACK = b"\x00\x00\x00\xff"


def _paint(page, x, y, width, height, ink):
    run = ink * width
    for line in range(y, y + height):
        start = 4 * (line * 128 + x)
        page[start:start + len(run)] = run


def _price(page, x, y, price):
    _paint(page, x, y, 11, 5, _PAPER)
    for column, number in enumerate(str(price)):
        for dy, mask in enumerate(_DIGITS[int(number)]):
            for dx in range(3):
                if mask & (4 >> dx):
                    _paint(page, x + 4 * column + dx, y + dy, 1, 1, _BLACK)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def color():
        return bytes((draw(200), draw(200), draw(200), draw(64)))

    proofs = []
    for _ in range(3):
        page = bytearray(_PAPER * (128 * 96))
        _paint(page, 0, 0, 128, 10, color())
        cards = []
        for i in range(9):
            x, y = 5 + 40 * (i % 3), 14 + 26 * (i // 3)
            _paint(page, x, y, 36, 13, color())
            _paint(page, x, y + 15, 12 + draw(10), 2, _BLACK)
            price = 100 + draw(900)
            _price(page, x + 25, y + 15, price)
            cards.append((x, y, price))
        proofs.append(bytes(page))
        for edit in range(8):
            j = draw(len(cards))
            x, y, price = cards[j]
            if edit % 3 == 2:
                _paint(page, x, y, 36, 13, color())
            else:
                price = 100 + (price - 100 + 1 + draw(899)) % 900
                _price(page, x + 25, y + 15, price)
                cards[j] = x, y, price
            proofs.append(bytes(page))
    return {"CMYK ink totals for catalog proof revisions": tuple(proofs)}
