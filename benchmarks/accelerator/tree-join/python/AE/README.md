# Counting weighted joins by subtree

Process tables in reverse order. Each subtree reports a count and a sum of weight products per key requested by its parent. Fixing a parent row makes choices in separate subtrees independent. Multiply their counts, then multiply their sums and the row weight. Add both contributions across rows with the same outgoing key. Duplicate rows contribute separately. A zero sum still represents matches.

Intersect siblings using the same parent column before scanning rows. If that column also groups the rows, its factor can be applied once per group. At most two other columns need probes.

With at least four probes per distinct key and a span at most twice the key count, build an offset array. Bounds checks and empty cells distinguish missing keys. Other probes use dictionaries. The array costs setup and temporary space. Large intermediate integers, many distinct keys and sorting the final labels can dominate.
