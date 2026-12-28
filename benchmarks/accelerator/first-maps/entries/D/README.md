# Pallet spaces for warehouse stock

Each stock line describes a quantity of one product and its packing rules
from the catalog. The result is the number of pallet spaces that line needs.
A partial carton occupies a whole carton position. A partial layer uses a
layer, and a partial pallet needs its own space. Lines are independent.
Products cannot share a space, and there are no other packing constraints.

The last six decimal digits of the input form three two-digit fields. From
left to right they store units per carton, cartons per layer and layers per
pallet, each reduced by one. Leading zeros are implicit. The remaining
digits give the unit count. Every integer from zero through one trillion
has a defined interpretation.

For example, `385110703` means 385 units with packing code `110703`.
A carton holds 12 units, a layer fits 8 cartons and a pallet takes 4 layers.
One pallet fits 384 units. The last unit brings the total to 33 cartons,
5 layers and 2 pallets. An empty line needs zero spaces.

## One batch

`convert` rounds up at each packing stage. In `fast`, the product of the
three packing sizes is the capacity of a full pallet. A given number of
pallets suffices exactly when their combined capacity covers the quantity.
One ceiling division therefore gives the same minimum. For zero units,
Python floor division of minus one by a positive capacity gives minus one,
so adding one yields zero.

Different counts can share a packing code. The function computes each
capacity once per call and stores it in a dictionary. A uniform batch needs
just one conversion. A batch of at least 32 records also gets an index of
complete records if the first 32 contain at most 24 distinct entries. The
function fills that index once and reads it back in the original order,
preserving duplicates.

Storage beyond the output grows with the number of packing codes and,
when indexed, distinct records. Short batches and many different packing
rules can make the dictionary more expensive than direct arithmetic.
A repetitive prefix can cause an unnecessary index, and a varied prefix
can miss later repetition. Neither affects the answers.

## Reproduction

`unique(seed, n)` visits 8192 positions with an odd stride, so the positions
cannot repeat before a complete cycle through this power of two. Each of
128 distinct packing codes has 64 lot numbers. For a fixed code, successive
lot numbers add 137 units modulo 10000. Even 63 increments total less than
10000, so those counts are distinct.

Run `python3 -B -bb check.py` with Python 3.10 or later. The checks include
both full sets, shorter prefixes, mixed orders and misleading samples.
An independent decimal decoder checks that every reported count fits the
quantity and that one fewer space would be insufficient.
