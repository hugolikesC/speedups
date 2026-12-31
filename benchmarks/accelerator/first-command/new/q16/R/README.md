# Handing off short print runs

A print room keeps a queue for each digital press. Once a press clears its backlog, it cycles through standing orders. A rush bundle saves the ticket it interrupted and returns there after its last job. A later rush can interrupt an earlier one. Different saved queues can therefore share the same remaining work.

A query starts with a loaded press and asks which ticket comes next after a given number of jobs. Each completed job charges three seconds for setup, the time to print all copies and any tray change needed for the next ticket. Card and label sheets take longer than plain paper. The total counts milliseconds through the final handoff.

Ticket numbers reflect intake order. Queries sample queue openings, rush bundles and individual tickets. Each replay assumes fixed speeds and immediate demand for repeat orders. It excludes jams, breaks and new arrivals.
