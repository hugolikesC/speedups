# Reusing a cleaning round across previews

Each wing occupies consecutive station numbers. A wing of at least 24 stations ends with a room whose successor is its supply closet. Following those links backwards finds the wing boundaries. A smaller building has just one wing.

For each requested wing, walk its floor circuit once. Record each station's position and elapsed seconds from the closet. Visit the meeting rooms in reverse numerical order, subtracting one position and the departure cost from the successor's coordinates.

Adding the requested steps to the starting position gives the destination. A negative position stays in the same corridor. Otherwise division gives complete rounds and a circuit index. Subtract the starting time coordinate from the final one and add the complete rounds' costs.

Short previews can run directly. Sparse batches trade array access for dictionaries. The method relies on the supplied numbering and fixed routes.
