"""Catalog headings for a tile supplier's stock export."""


def label():
    return "Format tile catalog paths as section headings"


def make(seed, n, k):
    if n == 0:
        return ()
    sections = ("wall tiles", "floor tiles")
    materials = ("ceramic", "porcelain", "glass", "terrazzo")
    shapes = ("square", "long rectangle", "hexagon", "chevron",
              "diamond", "narrow strip", "penny round", "large square",
              "triangle", "octagon", "fan mosaic", "basket weave",
              "herringbone", "subway", "picket", "brick mosaic")
    finishes = ("matte", "satin", "gloss", "textured")
    tones = ("pale", "deep", "muted", "light", "dark", "dusty", "cool", "warm")
    colors = ("blue", "gray", "green", "red", "teal", "brown", "violet", "yellow")

    # An odd stride permutes the 15-bit combinations of category fields.
    offset = seed * 7919 + (seed >> 15)
    stride = 3571 + 2 * seed
    paths = []
    for index in range(k):
        code = (offset + stride * index) & 32767
        section = sections[code >> 14]
        material = materials[(code >> 12) & 3]
        shape = shapes[(code >> 8) & 15]
        finish_name = finishes[(code >> 6) & 3]
        shade = tones[(code >> 3) & 7] + " " + colors[code & 7]
        paths.append(" / ".join((section, material, shape, finish_name, shade)))

    first = (seed - 1) * 8192 + 1
    return tuple(f"{paths[i % k]}|{first + i:013d}" for i in range(n))


def prepare(item):
    return item[:-14]


def finish(value):
    return value.title()


def fast(items):
    headings = {}
    sections = {}
    shades = {}
    result = []
    for item in items:
        path = item[:-14]
        heading = headings.get(path)
        if heading is None:
            parent, separator, shade = path.rpartition(" / ")
            prefix = sections.get(parent)
            if prefix is None:
                prefix = sections[parent] = parent.title() + separator
            color = shades.get(shade)
            if color is None:
                color = shades[shade] = shade.title()
            heading = headings[path] = prefix + color
        result.append(heading)
    return tuple(result)
