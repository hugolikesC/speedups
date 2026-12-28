# Shelf reservations for cartons

A warehouse reserves identical shelf compartments for lots of boxed goods. Each compartment has 1200 mm of clear width, 600 mm of depth and 400 mm of height. A lot contains identical cartons. Any face may be placed down. For repeatable loading, every carton in the lot follows one common orientation in a rectangular grid. The model assumes the stated dimensions include any necessary clearance.

A ticket is a nonnegative integer with four three-digit decimal fields, padded on the left if needed. In order they give the three labelled carton edges A, B and C in millimetres, followed by the number of cartons. Each field is between 1 and 999 inclusive.

The loading code selects the orientation with the highest capacity per compartment. The orientation numbers 1 through 6 denote ABC, BAC, ACB, CAB, BCA and CBA in width, depth and height order. Ties use the lowest number, even when several capacities would need the same number of compartments. The last digit of the code gives that orientation. The preceding digits give the number of compartments to reserve. Zero sends an oversize carton for separate handling.

For ticket `600300200017`, orientation 1 fits two across, two deep and two high. Orientation 2 also fits eight. The other orientations fit fewer. Seventeen cartons therefore require three compartments using orientation 1, giving code 31.

## Sharing a loading plan

The single-ticket calculation checks all six grids. The batch implementation first groups identical tickets in an ordered dictionary. It then groups distinct tickets by the three counts obtained by dividing 1200 by each edge and rounding down. This ordered triple determines all six capacities.

For a given edge, let q be the number fitting across 1200 mm. Exactly when m copies fit along 600 mm, twice as many fit along 1200 mm. The depth count is therefore q divided by two and rounded down. Tripling the 400 mm span gives the analogous height count. Both methods use the same orientation order, so a shared plan preserves the tie rule. Each ticket still uses its own quantity to round up the compartment count.

Distinct tickets come back in dictionary insertion order. For repeated tickets, a bulk lookup restores the entire original sequence. Both dictionaries are built inside the call. They require space proportional to the distinct tickets and distinct triples. When a small batch has many different triples, grouping and restoring order may cost more than direct evaluation. Mixed orientations within a compartment would require a different packing calculation.

## Synthetic orders

The generator visits a grid of 160 by 128 by 80 size combinations and 800 lot quantities. All edges advance in 5 mm increments. The grid size has only 2 and 5 as prime factors. The seed and item strides are coprime to that size, so successive positions do not repeat before a full cycle and different allowed seeds give different starting positions. The calculation accepts tickets outside that grid as long as the four fields satisfy the stated bounds.
