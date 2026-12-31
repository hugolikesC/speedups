# Keep sibling matches on the same parent row

Once a parent row is fixed, its children can choose matches independently. Multiplying their counts and weighted sums across a whole group too early can combine children that need different parent rows.

The first two cases have identical child tables. Swapping two keys in one parent column preserves each column’s frequencies. Yet seven matches worth 81 become five worth 73. Separate column summaries cannot distinguish those cases.

Other examples put both children on one column, hide the dependency below the root or let opposite signs cancel. A zero weighted sum can still represent several matches. The checks enumerate every choice.
