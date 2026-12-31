# Sharing paths in a deterministic workflow

Small requests and one-step or two-step cycles have direct answers. An isolated walk checks for a repeated state in successively doubled blocks. Once a checkpoint repeats, the solver knows the length and signed cost of one turn.

For larger batches one list indexed by state holds discovery tags, query positions and incoming branches. Each new trail either closes a cycle or joins an existing trail. Traversing those branches with an explicit stack keeps the shared suffix in place.

One transition decrements a stack index. Subtracting inclusive prefix sums charges the departing state and excludes the destination. A negative target index wraps around the cycle. Its floor quotient gives the negative number of turns, so signed costs work even when a cycle loses money. The solver copies cycle entries only before a branch would overwrite them.

Work and storage are O(states + queries). Initializing the dense list can dominate when a large workflow receives just a few longer requests.
