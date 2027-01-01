"""Find fabric stock codes on a cutting room's allocation forms.

Each code identifies a fabric, its roll width in centimetres and a dye
shade. Forms list metres reserved for each job. A few staple fabrics
recur across jobs and rooms. A stock review asks about both allocated
materials and codes in the same product lines from a retired palette.
"""

from random import Random


FABRICS = ("TWL", "LIN", "DNM", "FLC", "SAT", "CAN", "RIB", "MSH")
WIDTHS = (110, 130, 145, 160)


def _code(index, shades):
    style, shade = divmod(index, len(shades))
    fabric, width = divmod(style, len(WIDTHS))
    return f"{FABRICS[fabric]}-{WIDTHS[width]}-S{shades[shade]:03d}"


def _line(job, code, metres):
    return f"{job:05d} | {code} | {metres:03d} m\n"


def generate(seed, count, length, terms):
    rng = Random(seed)
    shades = list(range(1, 129))
    rng.shuffle(shades)
    current, retired = shades[:96], shades[96:]
    styles = len(FABRICS) * len(WIDTHS)
    catalogue = range(styles * len(current))
    staples = [_code(i, current) for i in rng.sample(catalogue, 12)]
    line_size = len(_line(0, staples[0], 0))

    files = []
    allocated = {}
    for number in range(1, count + 1):
        room = rng.randint(1, 8)
        header = f"Stock allocation {number:04d} | Cutting room {room}\n"
        header += "Job   | Fabric code  | Length\n"
        jobs = (length - len(header)) // line_size
        # Mix routine jobs with short runs of other materials.
        routine = jobs // 4
        orders = [_code(i, current) for i in rng.sample(catalogue, jobs - routine)]
        orders.extend(rng.choices(staples, k=routine))
        rng.shuffle(orders)
        lines = [header]
        for job, code in enumerate(orders, 1):
            allocated[code] = None
            lines.append(_line(job, code, rng.randint(2, 180)))
        files.append("".join(lines).encode("ascii").ljust(length))

    # All codes have the same width and the two palettes are disjoint.
    recent = min(len(allocated), 2 * terms // 3)
    queries = rng.sample(list(allocated), recent)
    old_orders = rng.sample(range(styles * len(retired)), terms - recent)
    queries.extend(_code(i, retired) for i in old_orders)
    rng.shuffle(queries)
    return tuple(files), tuple(code.encode("ascii") for code in queries)
