# Planning theatre prop changes

A stage manager compares plans for up to eighteen scene changes. Each plan
produces four requests in shuffled order. A short batch can end partway
through a plan.

The crew estimate matches cues to props by cart number. It counts crew
seconds for removing, carrying and placing every copy across repeated runs.
The rehearsal estimate tries every contiguous stretch of selected changes
once. Each stretch costs a fixed reset plus a time allowance per change,
all in seconds.

Between cues the carts move among two to five stations. Each cart carries
its stock balance relative to a common target. Supplies and use change it
by at most four pieces per move, keeping its magnitude within 492 pieces.

The cue sheet allows skips and retakes. Each walk returns the next cue
and accumulated seconds over budget. Negative totals mean time saved.
These synthetic plans ignore crew contention.
