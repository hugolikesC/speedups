"""Generated sync and document batches for direct or key-based evaluation."""

from hashlib import sha256
from html import escape
from random import Random


def _content(item):
    return item[1]


def _manifest(item):
    raw = item[1].removeprefix(b"\xef\xbb\xbf")
    body = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    lines = body.count(b"\n") + int(bool(body) and not body.endswith(b"\n"))
    return len(body), lines, sha256(body).digest()


def _profile(rng, number):
    fields = ["[terminal]", f"profile = {number:04d}",
              "locale = " + rng.choice(("fr-CA", "de-DE", "en-US", "da-DK")),
              "refresh_seconds = " + str(rng.choice((15, 30, 60))),
              "", "[sensors]"]
    for i in range(24):
        fields.append(f"channel_{i:02d}_gain_ppm = {rng.randint(990000, 1010000)}")
    if rng.randrange(5):
        fields.append("")
    eol = rng.choice(("\r\n", "\n"))
    bom = "\ufeff" if rng.randrange(8) == 0 else ""
    return (bom + eol.join(fields)).encode("utf-8")


def _profiles(seed):
    rng = Random(seed)
    items = []
    # Shared installations, individually calibrated units, regional images.
    for group, count in (("standard", 8), ("custom", 192), ("regional", 24)):
        files = [_profile(rng, len(items) + i) for i in range(count)]
        assignment = list(range(count)) * (192 // count)
        rng.shuffle(assignment)
        for i, index in enumerate(assignment):
            path = f"{group}/terminal-{i:04d}/sensor.ini"
            items.append((path, memoryview(files[index]).tobytes()))
    return items


def _ending(data):
    """Width of the first LF or CRLF and whether the file ends in LF."""
    stop = data.find(b"\n")
    if stop < 0:
        return 0, False
    width = 2 if stop and data[stop-1] == 13 else 1
    return width, data[-1] == 10


def _reports(seed):
    rng = Random(seed)
    # A common export template with one distinct report number per file.
    template = [b"## Inspection zones"] + [
        b"- [ ] Zone %02d, level %d" % (i, 1 + i//12) for i in range(48)
    ]
    styles = (b"\n", b"\r\n")
    bodies = [sep.join(template) for sep in styles]
    files = []
    for unit in range(2048):
        style = rng.randrange(2)
        sep = styles[style]
        header = b"# Report %05d, sector %d" % (unit, rng.randrange(32))
        if rng.randrange(40) == 0:
            files.append(header)
        else:
            body = sep.join((header, b"", bodies[style]))
            files.append(body if rng.randrange(5) == 0 else body + sep)
    return files


def _preview_key(job):
    return job[1], job[2]


def _preview(job):
    """Collapse whitespace, limit by Unicode code points, then escape as HTML."""
    _, data, limit = job
    text = " ".join(data.decode("utf-8").split())
    if len(text) > limit:
        text = text[:limit-1].rstrip() + "…"
    return escape(text, quote=True)


def _previews(seed):
    rng = Random(seed)
    notes = []
    for issue in range(128):
        site = rng.choice(("Café", "Bærgård", "茶園", "Côte", "Gärten"))
        count = rng.randint(10, 90)
        note = (f'Field note {issue:03d} — {site} & river access.\n\n'
                f'At the "south" entrance,\t{count} plots were sampled. '
                "The day's rainfall was < 5 mm.  Photograph the river gauge "
                "and mark readings > 20 cm before the next inspection.")
        notes.append(note.encode("utf-8"))
    tasks = [(i, limit) for i in range(len(notes)) for limit in (64, 128)] * 3
    rng.shuffle(tasks)
    return [[f"page-{j:04d}.html", memoryview(notes[i]).tobytes(), limit]
            for j, (i, limit) in enumerate(tasks)]


def _valid(record):
    return record[1][:record[2]]


def _extent(record):
    """Half-open span from the first to the last nonzero byte, if any."""
    data = _valid(record)
    rest = data.lstrip(b"\x00")
    if not rest:
        return None
    return len(data) - len(rest), len(data.rstrip(b"\x00"))


def _tails(seed):
    rng = Random(seed)
    # A short final read leaves unrelated bytes in the rest of the buffer.
    items = []
    for index in range(768):
        used = rng.choice((256, 512, 1024, 1536, 1792))
        mode = rng.randrange(8)
        if mode < 3:
            data = bytes(used)
        elif mode == 3:
            data = b"INDEX\x01".ljust(used, b"\x00")
        elif mode < 6:
            start = rng.randrange(used - 63)
            data = (bytes(start) + rng.randbytes(64)).ljust(used, b"\x00")
        else:
            data = rng.randbytes(used)
        buffer = data + rng.randbytes(2048 - used)
        items.append((index, buffer, used))
    return items


def cases(seed):
    """Yield (name, operation, fresh list factory, optional key projection)."""
    yield "o-profiles", _manifest, lambda: _profiles(seed), _content
    yield "o-endings", _ending, lambda: _reports(seed), None
    yield "o-previews", _preview, lambda: _previews(seed), _preview_key
    yield "o-tails", _extent, lambda: _tails(seed), _valid
