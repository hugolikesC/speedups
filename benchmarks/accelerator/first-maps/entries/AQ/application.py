"""Find the bound journal volume needed for each article on a reading list."""


def label():
    return "Library pull labels for bound journals"


def unique(seed, n):
    first_issue, first_title = divmod(seed, 1_000_000)
    items = []
    # Interleave reading lists for 32 journals with different issue spacing.
    for i in range(n):
        step, lane = divmod(i, 32)
        title = (first_title + lane) % 1_000_000
        issue = (first_issue + 269 * lane + step * (1 + lane % 6)) % 10_000
        article = (seed + lane + 17 * step) % 100
        items.append(title * 1_000_000 + issue * 100 + article)
    return tuple(items)


def convert(item):
    title, entry = divmod(item, 1_000_000)
    issue = entry // 100
    volume = issue // 8 + 1
    last = volume * 8
    return f"J{title:06d} V{volume:04d} issues {last - 7:05d}-{last:05d}"


def fast(items):
    labels = {}
    ranges = {}
    result = []
    for item in items:
        # Each block of 800 article codes shares a physical volume.
        block = item // 800
        text = labels.get(block)
        if text is None:
            title, offset = divmod(block, 1250)
            suffix = ranges.get(offset)
            if suffix is None:
                volume = offset + 1
                last = volume * 8
                suffix = " V%04d issues %05d-%05d" % (volume, last - 7, last)
                ranges[offset] = suffix
            text = "J%06d" % title + suffix
            labels[block] = text
        result.append(text)
    return tuple(result)
