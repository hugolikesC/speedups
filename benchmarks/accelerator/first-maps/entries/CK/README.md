# Shelf labels for uniform carton stacks

A restock list gives the shelf code, usable opening, carton size and
handling rule. Both dimension triples give width, depth and height in
millimetres. For example, the line

`C10-005-B/900x500x450/480x320x220/U`

produces the label

`C10-005-B/4/2x1x2/320x480x220`

The carton must stay upright. Turning it sideways about the vertical
axis makes room for two across, one deep and two layers. The label gives
the total, grid and oriented carton dimensions. A shelf that fits no
carton gets its code followed by `/HOLD`.

## Packing rules

A shelf uses one orientation throughout an axis-aligned rectangular grid.
F keeps every axis fixed. U permits swapping width and depth. R permits
all six permutations of the three axes. For each choice, integer division
gives the largest number along each axis. Multiplying the three counts
gives the grid capacity. The first maximum in original axis permutation
order wins ties. The calculation assumes any needed clearance has already
been deducted from the opening. Mixing orientations could fit more boxes.

## Batch implementation

Four zones, sixteen aisles per zone, thirty-two bays per aisle and four
levels per bay give 8192 distinct addresses. An odd stride visits each
address once because the address count is a power of two. Different
addresses can share an opening size and carton model.

The nine-character address and slash pass through unchanged. All packing
decisions depend only on the remaining text. The batch loop calculates
one plan per distinct combination of opening, carton and rule. It joins
that plan to each required address, including for HOLD labels. An ordered
dictionary handles repeated full rows. When all rows are distinct, its
values are already in the requested order. Otherwise a lookup per
original position restores duplicates. A constant batch needs just one
conversion and tuple repetition.

For n rows, u distinct rows and p distinct specifications, the general
path performs p conversions, with expected linear dictionary work in n
for bounded strings and temporary storage proportional to u plus p.
Both dictionaries start empty on every call. With many different
specifications or few rows, slicing and dictionary setup can outweigh
the saved parsing. A change to variable-width codes would also require
finding the first separator instead of using the fixed offset.
