# Direct loops for small join trees

This scalar solver assumes at most 128 rows per table and 4,096 combinations before filtering. A fixed endpoint turns its edge into a filter on the other table. For independent choices, unused tables multiply the result. Two independent columns can often be summed separately. Products within a row preserve their original pairing.

Each parent row filters its children before intervening loops run. An empty child cuts off that branch. Surviving selections append aligned row references only for tables the formula uses. Lazy maps read these lists after filling and apply integer arithmetic without revisiting the expression tree for each match.

Short queries avoid building indexes. Repeated keys can repeat scans, and dense joins can store one reference per requested table per match. Larger products may justify grouped sums.
