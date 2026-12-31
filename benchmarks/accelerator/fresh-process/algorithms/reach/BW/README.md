# Incremental reachability with destination masks

Give each requested destination a bit. A vertex starts with its own bit
if requested, covering paths of length zero. An iterative depth-first
search starts from the requested sources. Finished successors contribute
their masks by bitwise union. An edge back to an earlier open component
joins the components along that cycle. Their vertices can reach one
another, so they share a mask. When a root closes, all outgoing edges
have been covered. If a component reaches every requested destination,
all open ancestors do too, so that search can stop.

Each index pass examines each edge at most once. Wider masks make unions
costlier. The solver caps reachability rows at 2^26 bits per pass,
excluding destination bits and object overhead. Beyond that budget it
splits requests or groups breadth-first searches, optionally on reversed edges. Few
sources also use breadth-first search. Repeated searches can revisit
long shared paths, and sparse requests may not justify building masks.
