"""A reading app looks for letter cards in short birdwatching passages.

Practice sets repeat common letters and two-letter words. Pairs can also
match inside longer words. Every opening includes a bird on a perch, so
several short cards fit right away. Cards in block capitals miss because
the pages use sentence case.
"""

from random import Random


BIRDS = (
    b"robin", b"wren", b"jay", b"song thrush", b"goldfinch", b"starling",
    b"blackbird", b"sparrow", b"crow", b"magpie", b"pigeon", b"dove",
)
PERCHES = (
    b"low wall", b"high branch", b"wooden fence", b"gate", b"bench", b"post",
    b"stone step", b"fallen tree", b"shed roof", b"railing", b"stump", b"sign",
)
PLACES = (
    b"pond", b"stream", b"apple tree", b"wild roses", b"bridge", b"meadow",
    b"footpath", b"reeds", b"orchard", b"garden", b"lake", b"village green",
)
LIGHT = (
    b"early morning", b"late afternoon", b"evening", b"winter sun", b"spring rain",
    b"autumn mist", b"bright sunlight", b"shade", b"first light of day", b"fog",
)
ACTIONS = (
    b"tilts its head to listen", b"looks down at the grass", b"shakes its wings",
    b"hops up to a twig", b"flies off to find food", b"turns to face the wind",
    b"watches a falling leaf", b"sings a few notes", b"holds a seed in its beak",
    b"fluffs up its feathers", b"stays quite still", b"calls out to its mate",
)
NOTES = (
    b"We can hear it from the path.", b"We keep quiet and wait.",
    b"The other birds are out of sight.", b"A breeze moves the leaves.",
    b"There is a nest in the hedge.", b"We watch from a little way off.",
    b"A pair of ducks passes overhead.", b"Two more birds fly by.",
    b"We wonder if we will see it again.", b"I sketch it in my notebook.",
)


def generate(seed, count, length, terms):
    rng = Random(seed)
    scenes = len(BIRDS) * len(PERCHES) * len(PLACES) * len(LIGHT)
    files = []
    # Distinct opening scenes keep pages different even in a short reader.
    for first in rng.sample(range(scenes), count):
        page = bytearray()
        for paragraph in range(1 + length // 50):
            scene = first if paragraph == 0 else rng.randrange(scenes)
            scene, bird = divmod(scene, len(BIRDS))
            scene, perch = divmod(scene, len(PERCHES))
            light, place = divmod(scene, len(PLACES))
            page += b"In the %s, a %s is on the %s by the %s. " % (
                LIGHT[light], BIRDS[bird], PERCHES[perch], PLACES[place])
            page += b"It %s. %s\n" % (rng.choice(ACTIONS), rng.choice(NOTES))
            if len(page) >= length:
                break
        files.append(bytes(page[:length]))

    letters = b"a e i n o s t".split()
    short = b"is on by it to at of in we up as be so or an if my go us do he me no am".split()
    words = [rng.choice(letters), rng.choice(short[:3])]
    capitals = min(len(short), max(2, terms // 12))
    words.extend(w.upper() for w in rng.sample(short, capitals))

    # Draw additional letter pairs from the reading vocabulary.
    vocab = b" ".join(BIRDS + PERCHES + PLACES + LIGHT + ACTIONS + NOTES).lower()
    pairs = {vocab[i:i+2] for i in range(len(vocab)-1) if vocab[i:i+2].isalpha()}
    pool = sorted((pairs | set(short + letters)) - set(words))
    target = (2 * terms + 2) // 3
    words.extend(rng.sample(pool, min(len(pool), max(0, target - len(words)))))
    common = short + letters
    words.extend(rng.choice(common) for _ in range(terms - len(words)))
    rng.shuffle(words)
    return tuple(files), tuple(words)
