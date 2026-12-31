# Counting print batches across a repeating schedule

The first four fields count registered items and cartons, then completed
items and cartons. The remaining fields measure ribbon and roller travel
in millimetres and printhead dot firings. Each phase supplies incoming
quantities and a pair of dot rates. Label pitch, extra roller travel and
proof dots are fixed throughout the schedule.

Zero ticks preserve the input. The first tick prints the registered counts
minus the completed counts at the first phase’s rates. This difference can
have either sign. After each tick the only unprinted quantities are that
phase’s arrivals.

For T positive ticks, divide T minus one by the period length. Each phase
contributes the quotient in printed batches, plus one for phases in the
remainder prefix. Charge those arrivals at the next phase’s rates, wrapping
after the last phase. Add the final pending batch only to registrations.

Each printed label and each tick’s proof consumes one pitch. The algorithm
visits at most one period, uses constant auxiliary space and keeps exact
integer totals.
