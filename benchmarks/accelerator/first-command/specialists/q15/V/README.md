# Reconciling ticket rolls by stock balance

Group the five counters into sales and unsold paper. Sales include settled tickets and those issued on the open roll. Unsold paper includes both stocks and all waste. Printing moves the batch quantity from unsold paper into sales. Changing rolls also brings in the staged replacement quantity. Discarding blanks and printing tests move paper within the unsold group.

Each complete day therefore adds fixed amounts to both totals. Multiply these changes by the number of days. The last roll change determines which stock is loaded and how many reservations remain unsettled. Subtraction recovers settled sales and waste. Before the first change, use the actual opening reservation count.

The solver requires the five prescribed batches in order, with changes at evening and matinee reservations. It uses a constant number of integer operations and temporary values. Larger horizons increase the bit lengths of cumulative totals.
