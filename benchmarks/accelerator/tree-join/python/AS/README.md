# Filtering and grouping before a tree join

Follow each equality through all branches sharing a column. Every match must use a value inside the intersection of those columns’ ranges. Reject disjoint ranges and filter rows outside the intersection. When only one value remains possible, every surviving row agrees on it. Removing those edges splits the tree into independent components.

Keep only columns needed for remaining joins or the root label. Rows with identical projections have identical matching choices, so store their count and weight sum together. Work from leaves toward the root. Multiply counts and totals separately across independent branches, then add across alternative rows. Distributivity gives the sum of products even with negative weights. A zero total still represents a group. Independent components contribute one multiplier per statistic.

Range checks cost extra scans and cannot detect internal gaps. Exact key lookups handle those gaps. Distinct projections can require one dictionary entry per row.
