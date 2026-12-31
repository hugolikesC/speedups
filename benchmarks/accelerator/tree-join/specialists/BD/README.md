# Concert promotions by outlet

This solver assumes the fixed five tables, join columns and outlet grouping of application BU. It first counts variants and sums their weights by SKU. Each item adds its number of matching variants to its tour and multiplies their weight sum by its own points.

For a particular show row, any matching venue can pair with any matching merchandise choice. Counts multiply across those branches. Distributivity lets their weight sums multiply as well. Add the show contributions by show ID before processing orders. Each matching order updates one outlet’s running count and signed points. A zero weight never removes a match.

If one show ID survives, apply its multipliers once per outlet. Duplicates contribute independently, even for venues and shows. Only the final outlet labels need sorting. Intermediate memory grows with distinct keys, and the solver can process catalogues that no order uses.
