"""Full snapshots of a field guide editor and a workshop handbook publisher."""
from copy import deepcopy
from random import Random


class _History:
    """Append-only content versions. Each exported snapshot owns its containers."""

    def __init__(self):
        self.payloads = []
        self.frames = []

    def add(self, payload):
        version = len(self.payloads)
        self.payloads.append(payload)
        return version

    def save(self, table):
        live = {v: self.payloads[v] for v in table.values()}
        self.frames.append((table.copy(), deepcopy(live)))


_SITES = ("Café Quay", "East Bank", 'Lock "B"', "Heron Pool", "North Jetty", "Île Verte")
_BIRDS = (
    "mallards", "swifts", "mute swans", "grey herons", "sand martins",
    "coots", "starlings", "moorhens", "cormorants", "black-headed gulls",
    "greylag geese", "tufted ducks", "house sparrows", "pied wagtails",
)
_NOTES = (
    "The group moved upstream.", "The tide was still rising.",
    "Rain set in during the count.", "A boat passed just afterwards.",
    "We watched from the footpath.", "Light mist obscured the far bank.",
    "A second observer confirmed the count.", "The wind dropped briefly.",
)


def _text(text):
    return {"type": "text", "text": text}


def _paragraph(*spans):
    return {"type": "paragraph", "content": list(spans)}


def _manuscript(rng):
    history = _History()
    chapters = {}
    for site in _SITES:
        heading = {"type": "heading", "attrs": {"level": 2}, "content": [_text(site)]}
        blocks = [history.add(heading)]
        minute = rng.randrange(360, 540)
        for bird in rng.sample(_BIRDS, 10):
            minute += rng.randrange(2, 10)
            count = rng.randint(2, 18)
            lead = _text(f"{minute // 60:02d}:{minute % 60:02d} — {count} {bird}.")
            lead["marks"] = [{"type": "strong"}]
            blocks.append(history.add(_paragraph(lead, _text(" " + rng.choice(_NOTES)))))
        chapters[site] = blocks

    def save():
        # A path names a block's current position within its chapter.
        history.save({f"{site}/{i:02d}": v for site, blocks in chapters.items()
                      for i, v in enumerate(blocks)})

    def cite(blocks, index, plate):
        lead, note = history.payloads[blocks[index]]["content"]
        for suffix in (" See", " See plate", f" See plate {plate}", f" See plate {plate}."):
            blocks[index] = history.add(_paragraph(lead, _text(note["text"] + suffix)))
            save()

    first, second, third = rng.sample(list(chapters.values()), 3)
    i, j, k = (rng.randint(1, 10) for _ in range(3))
    plate = rng.randint(1, 24)
    original = first[i]
    save()
    cite(first, i, plate)
    save()  # Idle autosave.

    # Split a note at its sentence boundary, undo, redo, revise and join.
    whole = second[j]
    lead, note = history.payloads[whole]["content"]
    left = history.add(_paragraph(lead))
    right = history.add(_paragraph(_text(note["text"].lstrip())))
    second[j:j + 1] = [left, right]
    save()
    second[j:j + 2] = [whole]
    save()
    second[j:j + 1] = [left, right]
    save()
    revised = note["text"].lstrip() + " Check the photograph."
    second[j + 1] = history.add(_paragraph(_text(revised)))
    save()
    second[j:j + 2] = [history.add(_paragraph(lead, _text(" " + revised)))]
    save()

    # The plate belongs to a different sighting. Restore the old block by ID.
    first[i] = original
    save()
    cite(third, k, plate)
    quote = history.add({"type": "blockquote", "content": [
        _paragraph(_text("“The flock turned just as the light changed.”"))
    ]})
    third.insert(k + 1, quote)
    save()
    third.pop(k + 1)
    save()
    third.insert(k + 1, quote)
    save()
    save()
    return history.frames


_STUDIOS = (
    ("ce", "ceramics"), ("tx", "textiles"), ("ph", "photography"),
    ("bk", "bookbinding"), ("pr", "printmaking"), ("wd", "woodwork"),
)
_TOPICS = (
    "introduction", "opening-hours", "inductions", "booking", "floor-plan",
    "materials", "tools", "storage", "classes", "cleanup", "gallery", "faq",
)
_COMMON = ("accessibility", "conduct", "membership", "support")


def _handbook(rng):
    history = _History()

    def page(title):
        return history.add({"title": title, "revision": rng.randint(1, 40),
                            "read_minutes": rng.randint(1, 12)})

    def revise(version):
        old = history.payloads[version]
        return history.add({**old, "revision": old["revision"] + 1})

    def save(reverse=False):
        table = {f"{folder}/{slug}.md": v for folder, pages in folders.items()
                 for slug, v in pages.items()}
        history.save(dict(reversed(table.items())) if reverse else table)

    common = {slug: page(slug.title()) for slug in _COMMON}
    chapters = {}
    for code, studio in _STUDIOS:
        pages = {slug: page(studio.title() + " — " + slug.replace("-", " ").title())
                 for slug in _TOPICS}
        chapters[code] = {**pages, **common}
    folders = {f"manual/{code}": pages for code, pages in chapters.items()}
    save()
    save(reverse=True)  # Same manifest returned in reverse directory order.

    # Migrate the root, then replace the studio codes one directory at a time.
    folders = {f"handbook/{code}": pages for code, pages in chapters.items()}
    save()
    order = rng.sample(_STUDIOS, len(_STUDIOS))
    for code, studio in order:
        folders[f"handbook/{studio}"] = folders.pop(f"handbook/{code}")
        save()

    # Copy a chapter to review, revise three pages, publish, roll back and retry.
    studio = order[0][1]
    published, review = f"handbook/{studio}", f"review/{studio}"
    original = folders[published]
    draft = folders[review] = original.copy()
    save()
    for slug in rng.sample(_TOPICS, 3):
        draft[slug] = revise(draft[slug])
    save()
    folders[published] = folders.pop(review)
    save()
    folders[published] = original
    save()
    folders[published] = draft
    save()

    # One shared page changes everywhere. Withdraw and restore a different studio.
    slug = rng.choice(_COMMON)
    replacement = revise(common[slug])
    for pages in folders.values():
        pages[slug] = replacement
    save()
    path = f"handbook/{order[-1][1]}"
    archived = folders.pop(path)
    save()
    save(reverse=True)
    folders[path] = archived
    save()
    save()
    return history.frames


def cases(seed: int) -> dict[str, list[tuple[dict[str, int], dict[int, object]]]]:
    """Generate two independent version histories from a private random stream."""
    rng = Random(seed)
    return {"manuscript-edits": _manuscript(rng), "handbook-moves": _handbook(rng)}
