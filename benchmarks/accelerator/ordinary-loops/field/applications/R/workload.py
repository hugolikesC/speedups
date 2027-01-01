"""Count the files a picker displays after applying an extension filter.

A listing contains one ASCII filename per line, without directory paths.
The filter lists allowed extensions separated by spaces, without dots.
A leading dot hides a file. Only the suffix after the last dot counts,
so a .tar.gz file matches gz. Letter case is ignored on both sides.
Each matching entry contributes one, even if the same name occurs twice.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    formats = ("png", "jpg", "jpeg", "svg", "pdf", "csv", "txt", "md", "gz")
    stems = ("cover", "figure", "draft copy", "table", "chapter", "map.v2")
    endings = formats + ("tar.gz", "zip", "jpg.bak", "tmp", "")

    def spelling(ext):
        return rng.choice((ext, ext.upper(), ext.capitalize()))

    chosen = rng.sample(formats, rng.randint(3, 6))
    allowed = " ".join(spelling(ext) for ext in chosen)
    names = []
    for index in range(n):
        name = f"{rng.choice(stems)}-{index}"
        if rng.randrange(12):
            name += "." + spelling(rng.choice(endings))
        if rng.randrange(10) == 0:
            name = "." + name
        names.append(name)
    return "\n".join(names), allowed


def total(listing, allowed):
    extensions = {ext.lower() for ext in allowed.split()}
    count = 0
    for name in listing.splitlines():
        if name.startswith("."):
            continue
        _, dot, suffix = name.rpartition(".")
        if dot and suffix.lower() in extensions:
            count += 1
    return count


def check(listing, allowed):
    endings = tuple("." + ext.upper() for ext in allowed.split())
    return sum(1 for name in listing.splitlines()
               if name[:1] != "." and name.upper().endswith(endings))
