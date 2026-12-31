# Different match counts across disjoint labels

Every case separates root group labels from the key sets of its direct children. Those sets are also disjoint from each other. An optimizer that shares positions across independently numbered keys can silently combine unrelated rows.

In `crossed`, one row labelled 40 matches only the first branch and another matches only the second. Grouping before checking both branches invents combinations. Label 40 must disappear. Label −30 has nine matches and totals −18.

Other cases test unequal duplicate counts, strict gaps, inclusive ties and exclusions. An unreferenced child still multiplies the number of choices. A missing grandchild removes a path, while a zero score preserves it. Reversing row order must preserve every sorted answer.
