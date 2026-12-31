"""Wide literal searches in a static gallery's HTML export."""

from random import Random


def generate(seed, n, q):
    rng = Random(seed)
    media = (b"poster", b"postcard", b"woodcut", b"photograph", b"engraving", b"illustration")
    styles = (b"card", b"grid", b"compact", b"full-page")
    kinds = tuple(b'data-gallery-kind="%s"' % name for name in media)
    layouts = tuple(b'data-gallery-layout="%s"' % name for name in styles)
    title = b'data-gallery-slot="title"'
    edition = b'data-gallery-slot="edition"'
    work_format = b'data-gallery-work="W%06d"'
    colours = (b"Amber", b"Silver", b"Indigo", b"Green", b"Blue")
    subjects = (b"Dunes", b"River", b"Islands", b"Harbour", b"Hills", b"Sky")

    first = rng.randrange(100000, 900000)
    number = first
    export = bytearray()
    while len(export) < n:
        export.extend(b"<article %s %s %s>\n" %
                      (rng.choice(kinds), rng.choice(layouts), work_format % number))
        export.extend(b"    <span %s>%s %s</span>\n" %
                      (title, rng.choice(colours), rng.choice(subjects)))
        if rng.randrange(3):
            export.extend(b"    <span %s>%d</span>\n" % (edition, rng.randrange(1, 101)))
        export.extend(b"</article>\n")
        number += 1

    fields = kinds + layouts + (
        title, edition, b"data-gallery-", b'data-gallery-work="W', b'data-gallery-layout="carousel"'
    )
    syntax = (b"<", b">", b"\n", b"  ", b"   ", b"<article", b"</article>", b"<span")
    requests = []
    for _ in range(q):
        mode = rng.randrange(10)
        if mode < 3:
            word = rng.choice(kinds) + b" " + rng.choice(layouts)
        elif mode < 6:
            word = rng.choice(fields)
        elif mode < 8:
            word = work_format % rng.randrange(first, number)
        else:
            word = rng.choice(syntax)

        if rng.randrange(5):
            left = rng.randrange(n // 4 + 1)
            right = n - rng.randrange(n // 4 + 1)
        else:
            left, right = 0, n
        requests.append((left, right, word))
    del export[n:]
    return bytes(export), tuple(requests)
