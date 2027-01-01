"""Count extra cartons for successive shipments of square mural kits.

Each position in the mural has its own labelled stack of printed panels,
one panel per kit. The shop already supplies one carton per position.
Count the additional cartons to order when the first carton in each stack
also holds one foam pad. Positions never share cartons. Each successive
shipment adds one panel to each side of the mural and a few more kits.

Capacity and pad thickness are in panel layers. For a stack of m layers
and capacity c, (m+c-1)//c rounds the carton requirement up by using floor
division. The pad occupies less than one carton, so the padded requirement
z equals either the bare count y or y+1. After the supplied carton, that
leaves y-1 or y extra cartons for each of (side+x)^2 positions. Very long
runs are mathematical extrapolations of this synthetic order schedule.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    side = rng.randint(2, 12)
    capacity = rng.choice((13, 17, 19, 23, 29, 31))
    kits = rng.randint(1, 2 * capacity)
    growth = rng.randint(1, 4)
    pad = rng.randint(1, 4)

    # Prime capacities make the stack visit every remainder each period.
    # The highest residues of the biased numerator spill into a new carton.
    base = kits + capacity - 1
    bare = (growth, base, capacity)
    padded = (growth, base + pad, capacity)

    area = side * side
    # Expand (side+x)^2 times y, then subtract one carton per position
    # in shipments where the foam fits in the existing spare space.
    more = (0, 0, area, 0, 2 * side, 0, 0, 1, 0, 0)
    same = (-area, -2 * side, area, -1, 2 * side, 0, 0, 1, 0, 0)
    return n, bare, "<", padded, more, same


def direct(n, left, rel, right, yes, no):
    """Pack the panels first, then check whether spare space covers the pad."""
    growth, base, capacity = left
    kits = base - capacity + 1
    pad = right[1] - base
    side = yes[4] // 2
    extra = 0
    for x in range(n):
        panels = kits + x * growth
        boxes = (panels + capacity - 1) // capacity
        if boxes * capacity - panels < pad:
            boxes += 1
        extra += (side + x) ** 2 * (boxes - 1)
    return extra
