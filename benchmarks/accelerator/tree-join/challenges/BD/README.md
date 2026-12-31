# Swapping two joins that share a parent

Each pair keeps every row and child column fixed. Two siblings exchange their parent columns while a third keeps its original link. This changes which siblings must agree on a key.

The first pair uses reversed negative keys and duplicate rows. The second keeps both group counts unchanged while one weighted total moves from zero to 48. The third reuses an internal column for joins above and below it at both signed 32-bit limits. In the final pair, each child initially offers both keys. Grandchildren eliminate different choices, leaving one tree empty and the other with two groups.
