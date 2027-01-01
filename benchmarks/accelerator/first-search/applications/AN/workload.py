"""French exhibition catalogues exported as fixed-size UTF-8 pages.

Curators look up titles and combinations of technique and paper. Some
queries come directly from the printed entries. The rest use the same
subjects and techniques with seasons, lighting or papers absent from
this exhibition. Only complete entries are printed before space padding.
"""

from random import Random


SUBJECTS = (
    "La place", "Le marché", "L’écluse", "Les quais", "Le viaduc",
    "Le faubourg", "Les toits", "La promenade", "Le parc", "Le kiosque",
    "Les ateliers", "La gare", "Le moulin", "Le château", "L’allée",
    "La cathédrale", "La fontaine", "Les remparts", "La passerelle", "Le port",
)
SCENES = (
    "à l’aube", "au crépuscule", "sous la pluie", "sous la neige",
    "de nuit", "dans la brume", "à midi", "au printemps",
    "en été", "en hiver", "en automne", "par temps gris",
    "au soleil couchant", "au clair de lune", "après l’orage", "un matin de fête",
)
TECHNIQUES = (
    "Eau-forte", "Lithographie", "Pointe sèche", "Xylographie",
    "Aquatinte", "Encre de Chine", "Aquarelle", "Fusain",
    "Pastel", "Mine de plomb", "Sanguine", "Gouache",
)
PAPERS = (
    "papier vélin", "papier vergé", "papier teinté", "papier ivoire",
    "papier japon", "papier de Chine", "papier de Hollande", "papier blanc",
    "papier crème", "papier bleu", "papier gris", "papier de lin",
    "papier de coton", "papier fait main", "papier à grain", "papier filigrané",
)


def generate(seed, count, length, terms):
    rng = Random(seed)
    scenes, papers = list(SCENES), list(PAPERS)
    rng.shuffle(scenes)
    rng.shuffle(papers)
    titles = [f"{s} {v}" for s in SUBJECTS for v in scenes[:8]]
    labels = [f"{t} sur {p}" for t in TECHNIQUES for p in papers[:8]]
    other = [f"{s} {v}" for s in SUBJECTS for v in scenes[8:]]
    other.extend(f"{t} sur {p}" for t in TECHNIQUES for p in papers[8:])

    pages = []
    printed = {}
    number = 1
    for page in range(1, count + 1):
        data = bytearray(f"Catalogue d’exposition — Arts graphiques — Page {page:03d}\n\n", "utf-8")
        for _ in range(length // 32):
            title = rng.choice(titles)
            label = rng.choice(labels)
            year = rng.randint(1860, 1960)
            height, width = rng.randint(12, 56), rng.randint(12, 72)
            entry = (
                f"N° {number:04d}  {title}, vers {year}\n"
                f"{label}, {height} × {width} cm\n\n"
            ).encode("utf-8")
            if len(data) + len(entry) > length:
                break
            data.extend(entry)
            printed[title] = printed[label] = None
            number += 1
        pages.append(bytes(data).ljust(length))

    queries = rng.sample(list(printed), min(len(printed), 3 * terms // 5))
    queries.extend(rng.sample(other, terms - len(queries)))
    rng.shuffle(queries)
    return tuple(pages), tuple(query.encode("utf-8") for query in queries)
