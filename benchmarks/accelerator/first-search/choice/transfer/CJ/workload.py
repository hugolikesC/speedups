"""Synthetic UTF-8 book catalogues with a French subject vocabulary.

Each fixed-size export features one topic and related books from its shelf.
A vocabulary check searches for individual subjects, publication forms and
full headings. Two shelves are outside the collection. The list includes
subjects from both the featured and missing shelves, even for short lists.
"""

from random import Random


_SHELVES = (
    ("Botanique", "Écologie", "Zoologie", "Ornithologie", "Mycologie", "Génétique"),
    ("Géologie", "Océanographie", "Météorologie", "Climatologie", "Géographie", "Volcanologie"),
    ("Algèbre", "Géométrie", "Analyse", "Probabilités", "Logique", "Statistique"),
    ("Céramique", "Dessin", "Peinture", "Gravure", "Sculpture", "Photographie"),
    ("Poésie", "Théâtre", "Bande dessinée", "Conte", "Roman", "Littérature"),
    ("Boulangerie", "Pâtisserie", "Fromagerie", "Œnologie", "Cuisine", "Confiserie"),
    ("Informatique", "Robotique", "Électronique", "Optique", "Mécanique", "Acoustique"),
    ("Musique", "Opéra", "Chant", "Danse", "Chorégraphie", "Cinéma"),
    ("Histoire", "Archéologie", "Généalogie", "Paléographie", "Héraldique", "Numismatique"),
    ("Phonétique", "Syntaxe", "Traduction", "Lexicographie", "Étymologie", "Grammaire"),
)
_FORMS = (
    "abrégés", "actes de colloques", "annuaires", "bibliographies", "catalogues",
    "conférences", "dictionnaires", "documents numériques", "encyclopédies",
    "entretiens", "études de cas", "guides illustrés", "histoire", "lexiques",
    "manuels", "méthodologie", "ouvrages d’initiation", "ouvrages pour la jeunesse",
    "périodiques", "répertoires", "ressources en ligne", "revues", "thèses", "vocabulaire",
)


def _catalogue(rng, number, shelf, focus, length):
    data = bytearray(f"Sélection {number:04d} | {shelf[focus]}\n", "utf-8")
    for book in range(1, length + 1):
        main = focus if rng.randrange(3) == 0 else rng.randrange(len(shelf))
        related = (main + rng.randrange(1, len(shelf))) % len(shelf)
        record = (
            f"{number:04d}-{book:04d}\t{rng.randint(1970, 2025)}\t"
            f"{shelf[main]} — {rng.choice(_FORMS)} ; {shelf[related]}\n"
        ).encode("utf-8")
        if len(data) + len(record) > length:
            break
        data.extend(record)
    # Pad after the last complete record to preserve UTF-8 boundaries.
    return bytes(data).ljust(length)


def generate(seed, count, length, terms):
    rng = Random(seed)
    shelves = [rng.sample(s, len(s)) for s in _SHELVES]
    rng.shuffle(shelves)
    active = shelves[:-2]
    files = []
    for i in range(count):
        cycle, index = divmod(i, len(active))
        shelf = active[index]
        files.append(_catalogue(rng, i + 1, shelf, cycle % len(shelf), length))

    words = [active[0][0], active[1][0], shelves[-2][0], shelves[-1][0]]
    subjects = [topic for shelf in shelves for topic in shelf]
    broad = [topic for topic in subjects if topic not in words] + list(_FORMS)
    words.extend(rng.sample(broad, min(len(broad), terms // 4)))
    headings = range(len(subjects) * len(_FORMS))
    for code in rng.sample(headings, terms - len(words)):
        subject, form = divmod(code, len(_FORMS))
        words.append(f"{subjects[subject]} — {_FORMS[form]}")
    rng.shuffle(words)
    return tuple(files), tuple(word.encode("utf-8") for word in words)
