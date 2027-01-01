"""Italian showroom price sheets for wood furniture and upholstered pieces.

Shoppers search by model, material or full product description. Include a
model and finish from a displayed piece, plus finishes omitted this season.
Each sheet lists a different selection at consistent prices in euros.
"""

from random import Random


_MODELS = ("Arco", "Brezza", "Duna", "Faro", "Goccia", "Luce",
           "Marea", "Nido", "Onda", "Pioggia", "Riva", "Trama")

_DEPARTMENTS = (
    ("Mobili in legno",
     (("Madia", 680), ("Libreria", 520), ("Tavolo da pranzo", 840),
      ("Comodino", 145), ("Tavolino da caffè", 215), ("Cassettiera", 395),
      ("Scrivania", 440), ("Panca", 240)),
     ("rovere naturale", "noce canaletto", "frassino tinto", "olmo chiaro",
      "faggio evaporato", "ciliegio massello", "rovere spazzolato",
      "betulla verniciata", "mogano lucido", "castagno oliato")),
    ("Imbottiti",
     (("Poltrona", 510), ("Divano a due posti", 980), ("Divano letto", 1320),
      ("Pouf", 175), ("Sedia imbottita", 155), ("Letto matrimoniale", 1140),
      ("Divano a tre posti", 1260), ("Chaise longue", 715)),
     ("velluto senape", "lino écru", "pelle color cuoio", "cotone a righe",
      "bouclé avorio", "microfibra grigia", "ciniglia blu", "tela di canapa",
      "pelle scamosciata", "tessuto verde salvia")),
)


def generate(seed, count, length, terms):
    rng = Random(seed)
    catalogues = []
    queries = list(_MODELS)
    reserved = []
    for department, items, materials in _DEPARTMENTS:
        finishes = rng.sample(materials, len(materials))
        reserved.append(finishes[-1])
        queries.extend(finishes)
        queries.extend(kind for kind, _ in items)
        rows = []
        for model_no, model in enumerate(_MODELS):
            for material in finishes:
                queries.append(f"{model} in {material}")
            for kind, base_price in items:
                name = f"{kind} {model}"
                queries.append(name)
                for rank, material in enumerate(finishes):
                    description = f"{name} in {material}"
                    queries.append(description)
                    if rank < len(finishes) - 2:
                        euros = base_price + 5 * model_no + 15 * rank
                        price = f"{euros:,}".replace(",", ".")
                        line = f"{description}  |  € {price},00\n".encode()
                        rows.append((name, material, line))
        catalogues.append((department, rows))

    files = []
    for page in range(count):
        department, rows = catalogues[page % len(catalogues)]
        heading = f"Listino {page + 1:03d} | {department} | IVA inclusa\n"
        sheet = bytearray(heading.encode())
        # Even the shortest row takes over 32 bytes. Pad after the last full row.
        selection = rng.sample(rows, min(len(rows), length // 32 + 1))
        if page == 0:
            reserved.extend(selection[0][:2])
        for _, _, line in selection:
            if len(sheet) + len(line) > length:
                break
            sheet.extend(line)
        files.append(bytes(sheet).ljust(length))

    pool = [query for query in queries if query not in reserved]
    words = reserved + rng.sample(pool, terms - len(reserved))
    rng.shuffle(words)
    return tuple(files), tuple(word.encode() for word in words)
