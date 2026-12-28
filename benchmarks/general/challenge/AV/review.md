# When prefix repair can stop earlier

The submitted method is a useful general control for deterministic ordered
updates that quickly return to the previous state. Its main risk is a
persistent change to one component. Full state equality then fails even
when the rest of the work is reusable.

For example, read the entire wrap sequence beginning with `(1, 1, 0)`,
replace the first width with 40 and read the entire sequence again. The
state at the forced break changes from `(1, 0)` to `(2, 0)`. Every later
line number shifts by one. Full-state repair must revisit the suffix. The
competitor stops after the third word because later layout depends only
on the column. A bit per word records line advances. Counting set bits
before the query gives the absolute line number, with integer costs that
grow with sequence length.

For print queues, the competitor switches if differences persist across
two block lengths with more cached jobs left. A block maps incoming times `(p, b)` to
`(max(p+u, f), max(b+v, p+w, g))`. Appending a job preserves this form
by substitution. Editing one job invalidates its block and later boundary
states. With blocks of about √N jobs, one edit followed by one long read
can cost O(√N) after construction. The switch itself may cost another
full scan, and reads inside blocks replay their partial tails.

For blending the competitor updates cached colors eagerly until exact
convergence. It preserves integer rounding at every dab. This approach
and the initial queue and wrap modes can waste work when many writes
precede a short read. The submitted method can defer those repairs.
Column projection and block composition require application-specific
proofs. Full-state convergence works without either specialization.
No elapsed-time conclusion follows from these checks.

Run `python3 -B check.py PATH/TO/trial.py` with Python 3.10 or later.
