# Paper savings across press rotations

Each press starts with recurring tickets followed by contiguous rush queues. Walk from the lowest unprocessed ticket until the successor is at or below that start. Equality completes a rotation, even when tray order differs from ticket order. A smaller successor ends a rush queue and identifies its resume ticket.

Store tickets in dispatch order with prefix sums of departure costs. A query can finish inside its queue or continue on a rotation. Divide the starting rank plus remaining steps by the rotation length. The quotient counts wraps and the remainder gives the final rank. Two prefixes correct the charge for partial turns.

The first query longer than one step builds the linear ticket index. Each query then takes constant work and owns its signed result. Large products use arbitrary precision. The layout assumes at most 640 tickets per press.
