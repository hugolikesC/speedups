"""Read the view field from museum exhibit image filenames."""

from operator import itemgetter


def label():
    return "Extract museum photo view codes from asset filenames"


def unique(seed, n):
    views = b"FBLRTD"
    start = ((seed - 1) * 7919) % (1 << 30)
    names = []
    for number in range(start, start + n):
        exhibit, view = divmod(number, len(views))
        names.append(b"MX-%06d-%c.tif" % (exhibit + 1, views[view]))
    return tuple(names)


def convert(item):
    return item[-5:-4]


def fast(items):
    if not items:
        return ()
    if len(items) == 1:
        return (items[0][-5:-4],)
    view_field = itemgetter(slice(-5, -4))
    return tuple(map(view_field, items))
