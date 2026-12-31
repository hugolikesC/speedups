# Reusing saved print queues

Follow each new ticket until a ticket repeats or the walk reaches a known queue. Each newly discovered rotation stores its tickets and cumulative milliseconds before each departure. A rotation ticket at rank r starts with phase r and a correction equal to its negated cumulative time.

Working back through a backlog, each predecessor subtracts one from the phase and adds its own departure cost to the correction. Once a query reaches the rotation, dividing its job count plus phase by the period gives whole turns and the final rank. Add the correction to those turns and the final prefix.

Shorter queries skip saved blocks by distance to the rotation and subtract corrections at their endpoints. Each press has at most 232 tickets, bounding block visits. The index uses a dictionary for sparse starts and a list for broader coverage. It lasts one call.
