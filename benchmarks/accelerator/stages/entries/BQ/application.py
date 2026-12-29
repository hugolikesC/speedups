"""Create category breadcrumbs for products in a print catalog."""

from operator import itemgetter as _itemgetter


def label():
    return "Print catalog category breadcrumbs"


def make(seed, n, k):
    if not n:
        return ()
    products = (
        b"wall-art/posters", b"wall-art/canvas-prints",
        b"wall-art/framed-prints", b"wall-art/tapestries",
        b"home-decor/throw-pillows", b"home-decor/table-runners",
        b"home-decor/blankets", b"home-decor/tea-towels",
        b"stationery/notebooks", b"stationery/greeting-cards",
        b"stationery/wrapping-paper", b"stationery/bookmarks",
        b"bags-and-cases/tote-bags", b"bags-and-cases/zip-pouches",
        b"bags-and-cases/laptop-sleeves", b"bags-and-cases/phone-cases",
    )
    designs = (
        b"chevrons", b"offset-dots", b"pinstripes", b"bold-stripes",
        b"layered-waves", b"diamond-grid", b"gingham", b"arches",
        b"confetti", b"interlocking-rings", b"checkerboard", b"zig-zags",
        b"star-map", b"crosshatch", b"spirals", b"woven-tiles",
    )
    colors = (
        b"navy-and-gold", b"slate-blue", b"black-and-white", b"terracotta",
        b"teal", b"stone-grey", b"charcoal-and-silver", b"midnight-blue",
        b"turquoise", b"rust-and-sand", b"forest-green", b"copper",
        b"red-and-blue", b"indigo", b"platinum", b"sky-blue",
        b"warm-grey", b"bronze", b"blue-and-white", b"bright-yellow",
        b"violet", b"deep-red", b"ink-and-sand", b"steel-blue",
        b"graphite", b"gold-and-white", b"light-grey", b"clay",
        b"teal-and-gold", b"brick-red", b"black-and-gold", b"emerald-green",
    )

    # An odd stride permutes the 16 x 16 x 32 combinations.
    paths = []
    for residue in range(k):
        slot = (547 * (seed - 1 + residue)) % 8192
        product, variant = divmod(slot, 512)
        design, color = divmod(variant, 32)
        paths.append(b"/".join((products[product], designs[design], colors[color])))
    first_sku = (seed - 1) * 8192 + 1
    return tuple(b"%013d|" % (first_sku + i) + paths[i % k] for i in range(n))


def prepare(item):
    """Drop the 13-digit stock number and its field separator."""
    return item[14:].decode("ascii")


def finish(value):
    """Format the four category levels for the catalog's results page."""
    words = value.title().replace("-And-", " & ").replace("-", " ")
    return words.replace("/", " > ")


def fast(items):
    if not items:
        return ()
    paths = [item[14:] for item in items]
    labels = dict.fromkeys(paths)
    if len(labels) == 1:
        return (finish(paths[0].decode("ascii")),) * len(paths)

    # NUL gives each ASCII path a fresh title-case boundary.
    distinct = len(labels) == len(paths)
    batch = b"\0".join(paths if distinct else labels)
    words = batch.title().replace(b"-And-", b" & ").replace(b"-", b" ")
    rendered = words.replace(b"/", b" > ").decode("ascii").split("\0")
    if distinct:
        return tuple(rendered)

    # Only values change during the update. Insertion order stays fixed.
    labels.update(zip(labels, rendered))
    return _itemgetter(*paths)(labels)
