# Event photo margins from column totals

The fixed query combines every event with every package, lab quote and shipping rate. Columns retain their original positions. Delivery days do not enter the charge. After distributing the arithmetic, each product uses at most one field per table. Independent choices therefore let us multiply column sums, even when fields within a row are correlated.

For the subtotal before delivery, multiply total paid sets by the sum of package prices and the number of lab quotes. For each print size, multiply its total package quantity by its summed lab fee. Add those three products and charge that amount for every paid or gift set. Subtract total setup fees once per event and package. This subtotal repeats for every shipping rate.

Sleeve and parcel charges pair event quantities with summed courier fees. Repeat their cost for every package and lab, then deduct it.

Each relevant column needs one scan. Work grows linearly with total rows and uses a constant number of integer accumulators. Duplicate rows remain separate choices. An empty table gives zero.
