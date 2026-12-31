# Paper balances for repeating pallet lists

Carton numbers rise by one until a list ends. A backward pass records each carton's remaining list cost, exclusive end and next position after the list. Two suffixes give the charge for stopping inside a list. Crossing its end consumes the whole suffix, including the last departure.

A repacking list resumes in an earlier list. After at most three such jumps, the destination shares the same list end, which identifies the repeating pallet. Division counts whole pallets and the remainder selects the final carton. Only the final product and balance can exceed signed 64-bit arithmetic. Each result has independent mutable storage.

Sparse forecasts index a window extending 155 positions backward and 119 forward. This covers every reachable carton because pallets have at most 120 positions and three repacking lists add at most 36. Larger batches share a full index. Work and storage are linear in cartons plus queries.
