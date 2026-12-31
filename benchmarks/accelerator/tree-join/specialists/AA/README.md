# Counting export routes by map sheet

This specialist assumes the fixed six tables, join columns and sheet grouping of the aerial survey application. It groups the smaller camera table by profile and combines its counts and weight sums with matching rows of the other camera table. Flights carry those results to strip totals. On the delivery side, each order contributes its destination’s replica count and its quantity times the replica weight sum.

Each tile row chooses independently from the two branches. Multiplying their counts gives its route count. Multiplying their weight sums by the tile revision gives its contribution to the sheet total. Duplicates contribute separately and zero totals survive.

Tile keys from zero through the order count minus one address arrays directly. Every other key uses a dictionary to allocate a separate slot. Sparse keys can leave the array prefix unused. Sorting applies only to surviving sheets.
