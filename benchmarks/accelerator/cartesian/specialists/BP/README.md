# Gift box contribution across all offers

This specialist accepts BY’s fixed margin expression without inspecting it. Tables in order contain mugs (price, cost, grams, discount), tea and biscuits (units, unit price, unit cost, unit grams), and quotes (postage, fixed charge, rate, carton grams).

For one box let S, C and G be the combined selling price, cost and mass of both packs, multiplying each field by its own quantity. The contribution in thousandths of a cent is

    1000 × (price − cost + postage − fixed charge − C)
    + 10 × (100 − discount) × S
    − rate × (carton grams + mug grams + G)

Each pack sum repeats once per row in the other pack table. Mug discounts and quote rates vary independently of these sums. The rate and carton mass stay paired within each quote. The mug and delivery contribution repeats for every pack pair.

One pass per table and a fixed number of integer accumulators suffice. Duplicate rows count separately. Any empty table gives zero. A different formula requires a new derivation.
