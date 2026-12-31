# When a zero total still counts

A parent with weight zero can have many matching descendants. Removing it loses their count. Accepting it without checking both branches can create a group that has no matches.

Opposite weights can cancel before a join and leave a negative total afterward. In one example the last table matches a weight of five once and a weight of minus five twice. The three choices contribute minus five together.

Other cases include duplicate rows in sibling tables, extreme labels and products too large for binary64 to preserve every integer. The checker compares hand-derived answers with totals from exhaustive enumeration.
