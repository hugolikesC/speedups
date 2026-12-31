# Matching neighbors can hide a broken chain

Every adjacent pair of tables has matching rows. Removing either endpoint restores a path through all remaining tables. Yet each complete join is empty.

In the shortest example, the root requires 7 and the final table requires −2. One middle row carries 7 through both columns. The other carries −2. Testing the two columns independently would accept an impossible combination.

Longer chains repeat values across separate tracks, swap keys, or allow movement in only one direction. Duplicate routes also test cancellation. Without the last table, 512 matching choices have a combined weight of zero. Their group must still appear.
