# Staggered lunch service

A restaurant repeats a half-hour order book in six five-minute slots. Each order covers one portion. Diners receive plates every ten minutes. A courier collects boxes every fifteen minutes, starting one slot after the first table service.

The first five fields count portions being plated, prepared for takeaway, sealed, held at the pass and held on the pickup shelf. The last three record plates served, boxes dispatched and waiting time in portion-minutes since reporting began.

Each tick charges five minutes to every portion already waiting. Finished plates join the pass and sealed boxes join the shelf. A scheduled departure clears its queue, including fresh arrivals. Prepared boxes advance to sealing and new orders enter prep.

Both queues clear together in slot five. By the end of each cycle all five live counts depend only on bookings. Totals then grow linearly. The model assumes unlimited service capacity and no cancellations.
