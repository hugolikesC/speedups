"""Fixed-size excerpts from a field guide to birds of fictional islands.

Each chapter opens with local species and continues with widespread ones.
Index searches mix single capital letters, full names from the opening
entries and names from a separate region omitted from this edition.
"""

from random import Random


_COLOURS = (
    "Amber", "Bronze", "Coral", "Dusky", "Ember", "Frost", "Gold", "Hazel",
    "Indigo", "Jade", "Lilac", "Moss", "Ochre", "Pearl", "Rust", "Silver",
    "Teal", "Umber", "Violet", "White",
)
_MARKS = (
    "capped", "crested", "striped", "winged", "breasted", "tailed",
    "cheeked", "backed", "throated", "ringed", "browed", "spotted",
)
_KINDS = (
    "reedwhistler", "cinderwing", "driftpiper", "glowfinch", "cloudrunner",
    "siltbill", "foamrake", "raincaller", "cliffhopper", "shadewren",
    "saltglider", "dustcreeper", "brooktrill", "bristlejay", "mistdiver",
)
_HABITS = (
    "Feeds in pairs on the exposed mud at low tide.",
    "Follows the edge of the forest at dawn.",
    "Searches for insects under fallen leaves.",
    "Rests on bare rocks above the surf.",
    "Hides in tall grass beside freshwater pools.",
    "Builds a shallow nest in the forks of low trees.",
)
_CALLS = (
    "a rising whistle", "two hollow clicks", "a long trill",
    "a series of soft chirps", "a short descending rattle", "a low croak",
)


def _name(index):
    group, kind = divmod(index, len(_KINDS))
    colour, mark = divmod(group, len(_MARKS))
    return f"{_COLOURS[colour]}-{_MARKS[mark]} {_KINDS[kind]}"


def generate(seed, count, length, terms):
    rng = Random(seed)
    initials = min(20, terms // 4, terms - 4)
    letters = rng.sample("ABCDEFGHIJKLMNOPQRSTUVWXYZ", initials)
    name_count = terms - initials
    local = max(1, length // 1024)
    # Each entry exceeds 64 bytes. Leave enough to cut the last page mid-entry.
    extra = length // 64 + 1
    resident_count = local * count
    missing = max(2, name_count // 3, name_count - max(2, resident_count))
    pool = len(_COLOURS) * len(_MARKS) * len(_KINDS)
    indices = rng.sample(range(pool), resident_count + 2 * extra + missing)
    names = [_name(i) for i in indices]
    widespread = names[resident_count:-missing]
    notes = {}
    for name in names[:-missing]:
        entry = (f"{name}   {rng.randint(9, 54)} cm\n"
                 f"{rng.choice(_HABITS)} Its call is {rng.choice(_CALLS)}.\n\n")
        notes[name] = entry.encode("ascii")

    files, featured = [], []
    for island in range(count):
        birds = names[island * local:(island + 1) * local]
        birds.extend(rng.sample(widespread, extra))
        # The local entries and first two visitors fit before the cut.
        featured.extend(birds[:local + 2])
        heading = f"Island {island + 1} bird guide\n\n".encode("ascii")
        chapter = heading + b"".join(notes[name] for name in birds)
        files.append(chapter[:length])

    index = list(dict.fromkeys(featured))
    queries = rng.sample(index, name_count - missing)
    queries.extend(names[-missing:])
    queries.extend(letters)
    rng.shuffle(queries)
    return tuple(files), tuple(name.encode("ascii") for name in queries)
