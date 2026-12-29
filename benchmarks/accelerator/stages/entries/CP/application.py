"""Locate page objects on the folded sheets of a print job."""


def label():
    return "Print sheet labels for document layout objects"


def make(seed, n, k):
    """Visit a run of pages in a series of 128-page publications."""
    origin = (1009 * (seed - 1)) % (1 << 30)
    items = []
    for i in range(n):
        book, page = divmod(origin + i % k, 128)
        code = (book + 1) * 1000 + page + 1
        items.append(code * 100_000 + i)
    return tuple(items)


def prepare(item):
    """Extract the fixed-width page key used by the print manifest."""
    return f"{item // 100_000:010d}"


def _panel(slot):
    """Describe the sheet and panel for a zero-based slot in a section."""
    sheet, face = divmod(min(slot, 15 - slot), 2)
    side = "back" if face else "front"
    panel = "left" if slot % 2 else "right"
    return f", sheet {sheet + 1}, {side} {panel}"


def finish(value):
    """Turn a manifest page key into a press inspection label."""
    section, slot = divmod(int(value[-3:]) - 1, 16)
    return f"Job {value[:-3]}, section {section + 1}" + _panel(slot)


def fast(items):
    """Reuse whole labels, job names and sheet positions within this batch."""
    if not items:
        return ()
    labels = {}
    titles = {}
    positions = {}
    panels = [None] * 16
    result = []
    append = result.append
    for item in items:
        code = item // 100_000
        text = labels.get(code)
        if text is None:
            job, page = divmod(code, 1000)
            title = titles.get(job)
            if title is None:
                titles[job] = title = f"Job {job:07d}"
            position = positions.get(page)
            if position is None:
                section, slot = divmod(page - 1, 16)
                panel = panels[slot]
                if panel is None:
                    panels[slot] = panel = _panel(slot)
                positions[page] = position = f", section {section + 1}" + panel
            labels[code] = text = title + position
        append(text)
    return tuple(result)
