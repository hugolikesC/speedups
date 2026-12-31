# Reconciling ticket rolls between performances

A box office keeps one roll in its printer and another ready to load. Five counters track blanks left, blanks on the spare, tickets issued on the current roll, sales settled on closed rolls and wasted blanks. Every quantity counts individual tickets or blanks.

One tick prints a batch. The schedule starts with matinee door sales, then prints evening reservations, door sales and late releases. The fifth batch prints reservations for the next matinee. Both reservation batches start new rolls. The clerk settles the old sales, discards the tail, loads the spare, prints alignment tests and stages another roll.

The opening reservation count can vary slightly. Subsequent days repeat fixed orders. Each old counter contributes to exactly one new counter, so cumulative totals and composed offsets grow at most linearly. The plan assumes sufficient paper and excludes jams, refunds and unscheduled sales.
