"""An atlas editor checks a place index against fictional walking guides.

Each guide follows a chain of nearby landforms. The editor looks up terrain
labels, local names, featured walks and individual landmarks. The index also
covers a neighboring volume whose place names never occur in these guides.
"""

from random import Random


_ROOTS = ("Ald Bel Cor Del Esh Fen Gar Har Isk Jen Ker Lor "
          "Mar Nel Oth Per Ryn Sol Tor Uld Val Wen Yor Zev")
_ENDS = ("a an ara aris as aton avin eau en ere erra esh "
         "ia ien ell inor ira ith on ora oris os ula yne")
_TERRAIN = (
    ("Cape Cove Headland Spit Stack Sound", (
        "Tidal pools dot the ledges.", "Pale dunes curve around the bay.",
        "A low arch frames the sea.", "Seabirds nest on the outer cliffs.")),
    ("Peak Spur Saddle Ridge Pass Crag", (
        "The path winds through loose scree.", "A row of cairns marks the skyline.",
        "Look west for the hanging valley.", "The last bend overlooks a tarn.")),
    ("Bend Gorge Falls Rapids Bluff Bar", (
        "Willows line the floodplain.", "The river narrows below the footbridge.",
        "A gravel bank splits the stream.", "An old mill overlooks the bend.")),
    ("Cave Spring Sinkhole Plateau Ravine Cavern", (
        "A dry valley leads to the viewpoint.", "Pale limestone borders the trail.",
        "The stream disappears underground.", "Ferns cover the shaded rock.")),
)
_WAYS = ("an old cart track", "a narrow footpath", "the blue trail", "a stone road",
         "the long waymarked route", "the lower path", "a winding lane")


def generate(seed, count, length, terms):
    rng = Random(seed)
    names = [a + b for a in _ROOTS.split() for b in _ENDS.split()]
    rng.shuffle(names)
    cut = 4 * len(names) // 5
    local, nearby = names[:cut], names[cut:]
    zones = [(labels.split(), notes) for labels, notes in _TERRAIN]
    files = []
    kinds, towns, walks, landmarks = {}, {}, {}, {}

    for page in range(count):
        pos, zone = divmod(page, len(zones))
        labels, notes = zones[zone]
        places = local[zone::len(zones)]
        guide = bytearray(f"Walks around {places[pos]}\n\n", "ascii")
        start = f"{places[pos]} {rng.choice(labels)}"
        note = rng.randrange(len(notes))
        for leg in range(length):
            pos = (pos + rng.choice((-3, -1, 1, 2, 4))) % len(places)
            town, kind = places[pos], rng.choice(labels)
            end = f"{town} {kind}"
            title = f"{start} to {end}"
            distance = rng.randint(6, 89)
            note = (note + rng.randrange(1, len(notes))) % len(notes)
            line = (f"{title}\nFollow {rng.choice(_WAYS)} for "
                    f"{distance // 10}.{distance % 10} km. {notes[note]}\n\n")
            guide.extend(line.encode("ascii"))
            if len(guide) <= length:
                kinds[kind] = towns[town] = landmarks[end] = None
                if leg == 0:
                    walks[title] = None
            if len(guide) >= length:
                break
            start = end
        files.append(bytes(guide[:length]))

    queries = []
    for group in (kinds, towns, walks):
        queries.extend(rng.sample(tuple(group), min(len(group), terms // 8)))
    wanted = min(len(landmarks), 2 * terms // 3 - len(queries))
    queries.extend(rng.sample(tuple(landmarks), wanted))
    features = [label for labels, _ in zones for label in labels]
    for index in rng.sample(range(len(nearby) * len(features)), terms - len(queries)):
        town, kind = divmod(index, len(features))
        queries.append(f"{nearby[town]} {features[kind]}")
    rng.shuffle(queries)
    return tuple(files), tuple(q.encode("ascii") for q in queries)
