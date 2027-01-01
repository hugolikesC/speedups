"""Fictional hiking journals revisit landmarks on two circuits.

Searches mix place names, habitual actions and longer diary fragments.
Hits come from complete entries. A third of the queries describe places
left off both circuits, often using the same words as a recorded action.
"""

from random import Random

CIRCUITS = ("Wren Hollow", "Sorrel Ridge")
PLACES = (
    "sandstone arch", "twin firs", "split boulder", "plank bridge",
    "heather bank", "dry cascade", "bent signpost", "fern hollow",
    "reed pond", "stone steps", "fallen oak", "old lime kiln",
    "chalk bluff", "wooden stile", "mossy cairn", "pine saddle",
    "spring house", "slate outcrop", "little hut", "birch grove",
    "rope gate", "gravel ford", "rock shelter", "willow bend",
)
ACTIONS = (
    "rested by", "checked the map near", "heard a raven above",
    "ate a handful of raisins at", "took a photograph of", "hurried past",
    "spotted fresh tracks beyond", "tied my boots beside", "sketched",
    "drank some water at", "lost the path just past", "stopped short of",
    "watched the mist lift over", "found a feather near",
)
DETAILS = (
    "The wind had dropped.", "A thrush sang somewhere off to my left.",
    "My pack felt lighter.", "The mud kept sticking to my boots.",
    "It smelled of wet leaves.", "A narrow stream ran beside the trail.",
    "I could see the far hills again.", "The sun was on my back.",
    "No one else was in sight.", "A few drops landed on my sleeve.",
    "The grass brushed my knees.", "Two dogs barked in the distance.",
    "I had made good time.", "The shade was welcome.",
)
LEADS = ("I", "A little later I", "On the way up I", "After a while I", "Then I")


def generate(seed, count, length, terms):
    rng = Random(seed)
    places = rng.sample(PLACES, len(PLACES))
    starts = [(i, a) for i in range(16) for a in ACTIONS]
    rng.shuffle(starts)
    files, recorded = [], {}
    for book in range(count):
        start, first = starts[book % len(starts)]
        circuit = start // 8
        direction = rng.choice((-1, 1))
        lines = [f"{CIRCUITS[circuit]} notebook {book + 1}\n"]
        size = len(lines[0])
        for step in range(length // 32 + 1):
            place = places[8 * circuit + (start + direction * step) % 8]
            action = first if step == 0 else rng.choice(ACTIONS)
            phrase = f"{action} the {place}"
            lead = rng.choice(LEADS) if step % 8 else f"\nWalk {step // 8 + 1}\nI"
            line = f"{lead} {phrase}. {rng.choice(DETAILS)}\n"
            lines.append(line)
            size += len(line)
            if size <= length:
                recorded[phrase] = recorded[action] = recorded[place] = None
            if size >= length:
                break
        files.append("".join(lines)[:length].encode("ascii"))

    unvisited = places[16:]
    missing = unvisited + [f"{a} the {p}" for p in unvisited for a in ACTIONS]
    misses = terms // 3
    queries = rng.sample(list(recorded), terms - misses) + rng.sample(missing, misses)
    rng.shuffle(queries)
    return tuple(files), tuple(q.encode("ascii") for q in queries)
