"""Complete JSON snapshots for a prefix-flip puzzle and a sixteen-symbol grid."""
from json.encoder import encode_basestring_ascii as quote
from operator import itemgetter
from random import Random


class _StackWriter:
    """Two decimal digits per value, at most 64 positions."""

    def __init__(self, names):
        n = len(names)
        if n > 64:
            raise ValueError("two marker bytes per position require at most 64 positions")
        # All quoted label bytes are ASCII. Two disjoint high-byte ranges
        # stand for tens and units, indexed in the original input order.
        order = sorted(range(n), key=names.__getitem__)
        rows = (f"[{quote(names[i])},{chr(128 + i)}{chr(128 + n + i)}]" for i in order)
        self.template = ("[" + ",".join(rows) + "]\n").encode("latin-1")
        self.fixed = bytes(range(128))
        self.padding = bytes(128 - 2 * n)
        self.tens = bytes(10) + b"".join(bytes([c]) * 10 for c in b"123456789") + bytes(156)
        self.units = b"0123456789" * 10 + bytes(156)

    def encode(self, values) -> bytes:
        widths = bytes(values)
        tens = widths.translate(self.tens)
        if 0 in tens:
            raise ValueError("expected two-digit diameters")
        table = b"".join((self.fixed, tens, widths.translate(self.units), self.padding))
        return self.template.translate(table)


class _GridWriter:
    """Rows are trusted strings of dots and uppercase hexadecimal symbols."""

    def __init__(self, names):
        order = sorted(range(len(names)), key=names.__getitem__)
        self.reorder = None if order == list(range(len(names))) else itemgetter(*order)
        self.parts = [""] * (2 * len(names) + 1)
        for j, i in enumerate(order):
            prefix = "[[" if not j else '"],['
            self.parts[2 * j] = prefix + quote(names[i]) + ',"'
        self.parts[-1] = '"]]\n' if names else "[]\n"
        self.previous = None

    def encode(self, values) -> bytes:
        values = tuple(values)
        if values != self.previous:
            # No character in a valid row requires JSON escaping.
            self.parts[1::2] = self.reorder(values) if self.reorder else values
            self.reply = "".join(self.parts).encode("ascii")
            self.previous = values
        return self.reply


def _shuffler(seed):
    random = Random(seed).random

    def shuffle(items):
        out = list(items)
        for n in range(len(out), 1, -1):
            # Use reproducible random() draws, discarding a partial last bin.
            limit = (1 << 53) - (1 << 53) % n
            x = int(random() * (1 << 53))
            while x >= limit:
                x = int(random() * (1 << 53))
            j = x % n
            out[n - 1], out[j] = out[j], out[n - 1]
        return out

    return shuffle


def _stack(shuffle):
    # At most one pair of neighbors starts with consecutive diameters.
    pile = shuffle(range(10, 70, 2)) + shuffle(range(11, 70, 2))
    names = tuple(f"p{i:02d}" for i in range(len(pile)))
    frames = [tuple(pile)]

    def flip(k):
        pile[:k] = reversed(pile[:k])
        frames.append(tuple(pile))

    # Place the largest remaining disk below the rest of the unsorted prefix.
    for size in range(len(pile), 1, -1):
        pos = pile.index(9 + size)
        if pos == size - 1:
            continue
        if pos:
            flip(pos + 1)
        flip(size)
    return names, frames, _StackWriter


def _grid(shuffle):
    def axis():
        # Shuffle the four bands or stacks, then the rows or columns inside each.
        return [4 * group + k for group in shuffle(range(4)) for k in shuffle(range(4))]

    rows, columns = axis(), axis()
    symbols = shuffle("0123456789ABCDEF")
    board, holes, frames = [], [], []
    for i, r in enumerate(rows):
        line = []
        for j, c in enumerate(columns):
            value = symbols[(4 * r + r // 4 + c) % 16]
            if r % 4 == c % 4:
                holes.append((i, j, value))
                value = "."
            line.append(value)
        board.append(line)

    def capture():
        frames.append(tuple("".join(row) for row in board))

    capture()
    for step, (r, c, value) in enumerate(shuffle(holes), 1):
        board[r][c] = value
        capture()
        if step % 4 == 0:
            capture()  # A read-only inspection.
        if step % 8 == 7:
            board[r][c] = "."
            capture()
            board[r][c] = value
            capture()

    names = tuple(f"r{i:X}" for i in range(16))
    return names, frames, _GridWriter


def cases(seed: int) -> dict[str, tuple]:
    shuffle = _shuffler(seed)
    return {"prefix-flip-stack": _stack(shuffle), "hex-grid-progress": _grid(shuffle)}
