"""Count visible filenames that end in one of the requested extensions.

For short filters, lowercase the ASCII listing in one pass. A literal
dot before each ending ensures a match starts at the final dot, so a
successful match also guarantees that the name has a first character.
For longer filters, hash the extensions to bound the work per file.
"""


def total(listing, allowed):
    if not listing or not allowed:
        return 0
    extensions = allowed.split()
    count = 0
    # Cap the number of suffix comparisons per name.
    if len(extensions) <= 8 and listing.isascii():
        endings = tuple("." + ext.lower() for ext in extensions if "." not in ext)
        if not endings:
            return 0
        for name in listing.lower().splitlines():
            if name.endswith(endings) and name[0] != ".":
                count += 1
    else:
        # Lowercase just the suffix for context-sensitive Unicode mappings.
        wanted = {ext.lower() for ext in extensions}
        for name in listing.splitlines():
            dot = name.rfind(".")
            if dot > 0 and name[0] != "." and name[dot + 1:].lower() in wanted:
                count += 1
    return count
