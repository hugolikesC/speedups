"""Fixed-length excerpts from synthetic regional botanical surveys.

The Latin binomials are invented combinations, not taxonomic records.
The checklist includes two focal plants named in the survey headings,
other regional candidates, and names from a separate unsurveyed flora.
"""

from random import Random


_GENERA = """
Achillea Agrostis Alchemilla Anemone Aquilegia Arabis Arenaria Artemisia
Calamagrostis Campanula Cardamine Carex Centaurea Clematis Corydalis Crepis
Dactylis Deschampsia Digitalis Draba Drosera Euphorbia Festuca Fragaria
Gentiana Iris Linaria Lobelia Lonicera Luzula Lysimachia Malva
Melica Mentha Myosotis Oxalis Parnassia Pedicularis Plantago Poa
Potentilla Primula Rosa Salix Saxifraga Silene Veronica Viola
"""
_EPITHETS = """
alba alpina angusta aquatica arvensis aurea borealis brevifolia
caerulea canescens cinerea cordata dentata diffusa erecta flava
glabra gracilis hirta humilis incana lacustris lanceolata latifolia
maculata maritima montana nana nemoralis palustris parviflora pratensis
repens rosea rubra rupestris saxatilis stricta sylvatica villosa
"""
_SITES = (
    "Upper valley, stream banks", "West ridge, rocky slopes",
    "Coastal plain, dune hollows", "South basin, wet meadows",
    "Central hills, woodland edges", "East plateau, open grassland",
    "North range, alpine ledges", "Lower valley, gravel bars",
)
_STAGES = ("in bud", "flowering", "setting seed", "vegetative", "in fruit")


def generate(seed, count, length, terms):
    rng = Random(seed)
    names = [g + " " + e for g in _GENERA.split() for e in _EPITHETS.split()]
    rng.shuffle(names)
    regional = 96 * len(_SITES)
    files = []
    for i in range(count):
        site = i % len(_SITES)
        flora = names[site:regional:len(_SITES)]
        common = flora[:8]
        header = (f"Transect {i + 1:03d} | {_SITES[site]} | "
                  f"Focal species: {names[i % regional]}\n")
        lines = [header]
        size = len(header)
        # Each ASCII observation occupies at least 32 bytes.
        for plot in range(1, length // 32 + 2):
            if size >= length:
                break
            plant = rng.choice(common if rng.randrange(3) == 0 else flora)
            cover = rng.randrange(1, 81)
            line = f"Plot {plot:03d}: {plant}, {cover}% cover, {rng.choice(_STAGES)}.\n"
            lines.append(line)
            size += len(line)
        files.append("".join(lines)[:length].encode("ascii"))

    local = 2 * terms // 3
    words = names[:2] + rng.sample(names[2:regional], local - 2)
    # No epithet is a prefix of another, so the reserve gives exact misses.
    words.extend(names[regional:regional + terms - local])
    rng.shuffle(words)
    return tuple(files), tuple(word.encode("ascii") for word in words)
