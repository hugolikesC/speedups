# Tour margins from three scans

The first table holds capacity, withheld seats, cost per rider and fixed cost. The next two hold passenger counts and fares in the same four categories. The specialist checks the exact expression tree for available seats times the difference between gross receipts and 100 times rider cost, less 100 times fixed cost.

For each departure, subtract withheld seats from capacity. Sum these differences as S. Also sum each difference times its own rider cost plus the fixed cost as C. Keeping that multiplication within each row preserves correlations.

Each mix pairs with every fare card. Distributivity turns total gross receipts into the dot product G of their four column sums. With M mixes and F cards, the result is S × G − 100 × M × F × C. Extra unused tables multiply it by their lengths.

Each table needs at most one scan. A zero S or four zero totals on the smaller side let the calculation skip the remaining revenue work.
