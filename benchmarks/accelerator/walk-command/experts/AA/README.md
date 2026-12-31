# Jumping between conveyor transfers

Markers increase by one along each launch arm, feeder and belt. A backward
scan stores each segment’s exclusive end and the sum of departure costs
through its last marker. Subtracting two such sums gives the exact cost
of stopping inside a segment.

An arm enters the feeder, which enters a belt. Only the belt transfers
back into its own segment. After that transfer, division gives the number
of full laps and the final displacement. A partial lap uses one more
subtraction. Signed costs require no monotonicity.

Each section contains at most 135 markers. A window extending 134 markers
each way therefore covers every reachable marker. Sparse batches use
windows when their combined size fits one register scan. Total work and
storage are linear in markers plus queries.

Segment sums fit 32 bits. Lap products outside proven signed bounds use
arbitrary precision. Each answer owns its integer.
