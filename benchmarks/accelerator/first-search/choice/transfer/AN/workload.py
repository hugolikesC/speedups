"""Alphabetized draft pages for a dictionary of imaginary bird names.

Contributors use different regional spellings. An editor searches for both
spellings of the colour in each sampled headword. Each combination of colour,
marking, habitat and bird has one entry, so only one spelling is in print.
"""

from random import Random


_COLOURS = ((b"grey", b"gray"), (b"ochre", b"ocher"), (b"sulphur", b"sulfur"))
_MARKS = (
    b"backed banded bellied billed breasted browed capped cheeked "
    b"chested crested crowned eyed faced flanked footed headed "
    b"necked rumped shouldered spotted striped tailed throated winged"
)
_HABITATS = (
    b"bay bog brook bush cliff coast creek delta dune fen forest grove "
    b"hill lake marsh meadow moor prairie reef ridge river shore valley wood"
)
_BIRDS = (
    b"bunting chat crake crow dove duck falcon finch flycatcher gull hawk "
    b"heron jay kite lark owl parrot pipit plover quail rail robin sparrow "
    b"starling swift tanager tern thrush vireo warbler weaver wren"
)
_CALLS = (
    b"low double whistle", b"rising trill", b"rapid series of clicks",
    b"high fluting song", b"soft rattling call", b"long descending note",
)


def generate(seed, count, length, terms):
    rng = Random(seed)
    marks, habitats, birds = _MARKS.split(), _HABITATS.split(), _BIRDS.split()
    vocabulary = len(_COLOURS) * len(marks) * len(habitats) * len(birds)
    # Every definition occupies at least 64 bytes including the headword.
    limit = length // 64 + 1
    codes = iter(rng.sample(range(vocabulary), count * limit))
    files, heads = [], []
    for _ in range(count):
        remaining = length
        entries = []
        for _ in range(limit):
            code, bird = divmod(next(codes), len(birds))
            code, habitat = divmod(code, len(habitats))
            colour, mark = divmod(code, len(marks))
            tint = rng.choice(_COLOURS[colour])
            head = b"%s-%s %s %s" % (tint, marks[mark], habitats[habitat], birds[bird])
            entry = b"%s  n. A %s of the %s, distinguished by its %s.\n" % (
                head, birds[bird], habitats[habitat], rng.choice(_CALLS)
            )
            if len(entry) > remaining:
                break
            remaining -= len(entry)
            entries.append(entry)
            heads.append(head)
        files.append(b"".join(sorted(entries)).ljust(length))

    variants = {pair[i]: pair[1 - i] for pair in _COLOURS for i in (0, 1)}
    words = []
    for head in rng.sample(heads, (terms + 1) // 2):
        tint, suffix = head.split(b"-", 1)
        words.extend((head, variants[tint] + b"-" + suffix))
    rng.shuffle(words)
    return tuple(files), tuple(words[:terms])
