# Shelf use at a collection depot

A standard carton reserves one shelf for two days. A bulky carton reserves two shelves for three days. Each arrival day counts as a full day. The depot starts with two opening deliveries already recorded, then alternates between two delivery manifests.

The first four fields give standard and bulky carton counts for today and tomorrow. The next three count yesterday’s standard and bulky cartons and the bulky cartons from two days ago. Each step charges occupied shelves to the cumulative shelf-days, ages the retained cartons and swaps the manifests.

The first seven fields only copy earlier values. The daily charge has coefficient sum eight, so after t days every transformation row has absolute sum at most 1 + 8t. Even at 10¹⁵ days, initial magnitudes up to one million need at most 73 result bits.

The model assumes sufficient shelving, fixed collection dates and no early pickups.
