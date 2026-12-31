# Filtering a tree join from the root

Each parent projects the keys its surviving rows can supply to a child. The child discards rows outside that set before exploring descendants. Siblings sharing a parent column start with the smallest input table. Each sibling narrows the keys allowed for the next.

A subtree returns the count and sum of weight products for each matching key. Given a parent row, choices in separate branches are independent. Multiplying counts and multiplying sums therefore accounts for every combination. The parent applies its own weight once and adds contributions across rows, including duplicates. Children keyed by the output column can multiply a whole group after aggregation. A zero sum never removes a matching key.

Every visited table still needs a scan. Dense matches can make projection sets and filtered row lists extra work. Arithmetic costs grow with integer size. The final step sorts the surviving root labels.
