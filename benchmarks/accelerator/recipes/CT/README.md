# Which library jobs need to start first?

A public library keeps 320 work slots for shelf labels, batches of reader holds and room bookings. After each dispatch update, the board shows the 12 jobs that must start soonest to meet their deadlines. Each row gives the zero-based slot, ticket number, destination, job type and start minute from midnight. Ties go to the lower slot. This is a priority list. It does not assign staff or check room availability.

Each immutable ticket carries a number, destination, type, deadline in minutes, positive unit count and a Boolean option. The example uses these planning allowances in minutes.

* Shelf labels take 3 for setup, 2 per started sheet of 12 and 1 per started group of 4 for mounting. Lamination adds 4.
* Holds take 2 for setup, 1 per volume and 3 per started tote of 8. A second stack pickup adds 5.
* Room setup takes 5 plus 2 per started group of 6 seats. Testing the projector adds 7.

A dozen labels due at 10 AM without lamination take 8 minutes, so work must begin by 9:52 AM. Two bays with this request share the calculation and keep separate rows. The model assumes that travel time is independent of destination.

The payload pairs an initial tuple of tickets and display limit with a sequence of frames. Each frame replaces tickets at distinct existing slots before the board is read. An empty frame simply reads it. The direct implementation computes priorities for incoming tickets and uses a stable descending sort of all slot numbers whenever a score changes. Both implementations rebuild visible rows from the current tickets, so a rerouted job shows its new destination even when its score stays the same.

The integrated path uses keyed `map` to compute duration minus deadline. The key contains exactly the type, deadline, units and option. The resulting scores initialize `rank`. For each update, pairing mapped scores with the original slots lets the index receive only changed absolute scores. A larger score means an earlier start. Adding location-dependent work would require changing the projection and its key together.

Local updates include small batches, common deadlines, rerouting and occasional unchanged displays. Turnover replaces half to three quarters of the board per batch with more varied deadlines and quantities. Index setup, key construction and cache maintenance can outweigh a few integer operations. Large batches also leave less ranking work to reuse, and sorting a few hundred positions is a competitive alternative.
