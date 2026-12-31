# Pruning a tree join from the root

For each child, surviving parent rows request slots for their distinct join keys. A short key range uses an array with holes. Wider ranges use a hash map. Only matching rows continue into the child’s subtree. Siblings can reuse slot numbers when they use the same column and the parent rows remain unchanged.

Each slot adds the counts and signed weight totals of alternative child rows. For a fixed parent row, different branches choose independently, so their counts multiply and their weight totals multiply by distributivity. Only a zero count eliminates a row. The root combines duplicate labels and sorts the results.

Trying smaller tables first can prune later work, though size poorly predicts selectivity. Every visited child still needs a scan. Each active level holds rows and an index. Only one subtotal array is live at once. Exact arithmetic assumes intermediate counts and sums of absolute weight products stay within 2^120.
