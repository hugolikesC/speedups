"""Preflight a publisher's fixed-grid print proofs for horizontal and vertical overflow."""

from random import Random


_COLUMNS = 80
_ROWS = 60
_LABEL = "Preflight for a new releases catalog"


def _height(edge):
    return edge[0] + (edge[2] != 0)


def _page(body):
    widths = list(map(len, body.split(b"\n")))
    edge = (len(widths) - 1, widths[0], widths[-1])
    width = max(widths)
    bad = sum(w > _COLUMNS for w in widths) if width > _COLUMNS else 0
    return edge, _height(edge), width, bad


def _report(pages):
    # Even an empty stream has one open page fragment.
    widest = wide = tallest = tall = 0
    for i, (edge, rows, width, bad) in enumerate(pages):
        if i == 0:
            first = edge
        if width > widest:
            widest = width
        if rows > tallest:
            tallest = rows
        wide += bad
        tall += rows > _ROWS
    return i, widest, wide, tallest, tall, first, edge


def scan(data):
    return _report(map(_page, data.split(b"\f")))


def merge(a, b):
    na, wa, xa, ha, ya, first, left = a
    nb, wb, xb, hb, yb, right, last = b

    # The final row of the left fragment meets the first row of the right.
    width = left[2] + right[1]
    joined = (left[0] + right[0],
              left[1] if left[0] else width,
              right[2] if right[0] else width)
    height = _height(joined)
    wide = xa + xb - (left[2] > _COLUMNS) - (right[1] > _COLUMNS) + (width > _COLUMNS)
    tall = ya + yb - (_height(left) > _ROWS) - (_height(right) > _ROWS) + (height > _ROWS)
    return (na + nb, max(wa, wb, width), wide, max(ha, hb, height), tall,
            first if na else joined, last if nb else joined)


class _Proof:
    def __init__(self):
        self.previous = None
        self.pages = ()

    def apply(self, data):
        if data == self.previous:
            return self.answer

        pages = []
        start = 0
        n = len(data)
        while True:
            i = len(pages)
            same = False
            if i < len(self.pages):
                body, stats = self.pages[i]
                end = start + len(body)
                # An exact prefix is reusable only at a real page boundary.
                same = ((end == n or (end < n and data[end] == 12))
                        and data.startswith(body, start))
            if not same:
                end = data.find(b"\f", start)
                if end < 0:
                    end = n
                body = data[start:end]
                stats = _page(body)
            pages.append((body, stats))
            if end == n:
                break
            start = end + 1

        self.answer = _report(stats for _, stats in pages)
        self.previous = data
        self.pages = pages
        return self.answer


def special():
    return _Proof()


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    subjects = ("Architecture", "Bookbinding", "Ceramics", "Drawing", "Gardens",
                "Maps", "Photography", "Printmaking", "Textiles", "Woodwork")
    prefixes = ("Practical", "Everyday", "Regional", "Modern", "Studio", "Visual")
    formats = ("Guide", "Atlas", "Handbook", "Reader", "Manual")
    bindings = ("paperback", "cloth", "spiral")

    def listing(code, subject):
        title = "%s %s %s" % (prefixes[draw(len(prefixes))], subject,
                              formats[draw(len(formats))])
        binding = bindings[draw(len(bindings))]
        note = draw(56)
        suffix = "  with supplementary charts" if note == 0 else "  revised" if note < 8 else ""
        text = "%05d  %-32s  %-9s  %3d pp%s" % (code, title, binding, 8 * (6 + draw(65)), suffix)
        return text.encode("ascii")

    headers = tuple((s.upper() + "  NEW RELEASES\nCode   Title                             Binding    Pages\n\n")
                    .encode("ascii") for s in subjects)
    sections = [[listing(10000 + 100 * i + j, s) for j in range(52 + draw(8))]
                for i, s in enumerate(subjects)]
    next_code = 20000
    proofs = [b""]
    for _ in range(2):
        # Twelve checks per day. New copy arrives early and late. One
        # midday correction can interrupt the quieter review period.
        correction = 3 + draw(6)
        for slot in range(12):
            edits = 5 + draw(9) if slot < 3 or slot >= 9 else int(slot == correction)
            for _ in range(edits):
                i = draw(len(sections))
                rows = sections[i]
                j = draw(len(rows))
                action = draw(8)
                if action < 2 and len(rows) < 60:
                    rows.insert(j, listing(next_code, subjects[i]))
                    next_code += 1
                elif action == 2 and len(rows) > 40:
                    rows.pop(j)
                else:
                    rows[j] = listing(int(rows[j][:5]), subjects[i])
            proofs.append(b"\f".join(header + b"\n".join(rows) + b"\n"
                                      for header, rows in zip(headers, sections)))
    return {_LABEL: tuple(proofs)}
