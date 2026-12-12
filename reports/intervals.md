# Answering utilization questions from a calendar of events

A room manager needs to know how many bookings touch a time window, how much time was booked, how long the room was actually occupied and how many simultaneous bookings occurred at the busiest instant. The same four questions apply to computer jobs, checkout queues and device activity. These numbers differ whenever two activities overlap. Merely summing durations can overstate the time a resource was busy.

[IntervalIndex](../speedups/intervals.py) accepts integer start and stop times. An activity ending at noon and another starting at noon do not overlap. Repeated bookings count separately, empty intervals contribute nothing and time can extend far into the past or future. The data structure grows with the number of distinct endpoints, so using nanoseconds does not require allocating a billion entries per second.

## What happens at the boundaries

Sort all distinct endpoints. At each endpoint record the number of arrivals so far and the number still active after processing starts and finishes there. Between endpoints the active count cannot change. Multiply that count by the gap length to maintain a running total of booked time. Add the gap just once to a second running total whenever at least one booking is active.

Two binary searches locate the ends of a query. Start with the number already active at the left edge. Add the arrivals strictly after that edge and before the right edge. This counts distinct bookings touching the window, including ones that start and finish entirely inside it. A booking ending at the left edge contributes nothing. Subtracting the two cumulative totals and adjusting partial gaps yields both kinds of elapsed time.

A peak needs a different operation. A maximum outside the window cannot simply be subtracted from a running maximum. Divide the active counts into blocks of 32. Store each block maximum and maxima for groups of consecutive blocks whose lengths are powers of two. At query time scan the two boundary fragments. Two overlapping groups cover all whole blocks in between. Overlap is harmless because taking a maximum includes no addition.

## A useful comparison

The [benchmark](../benchmarks/intervals.py) generated 8,192 jobs over a year and asked 256 wide questions. Every method returned the same four integers for each window. An independent method clipped the jobs and swept the surviving events from scratch. It took 888.94 milliseconds. Sharing the endpoint and cumulative data but scanning every relevant active count for the peak took 27.65 milliseconds. A full sparse table over individual events took 13.57 milliseconds. The blocked version took 9.59 milliseconds, about 1.41 times as fast as the full table including construction.

The blocked maximum index needed 4,107 extra entries while the full table needed 196,624. These figures count references for maximum queries only. They exclude the shared endpoint data, Python container overhead and temporary construction memory. When both tables were already built, the full table answered the wide batch in 0.675 milliseconds and the blocked version in 0.693 milliseconds. The smaller index earned its advantage during setup.

## When to build it

One wide question favored a direct sweep. On short windows the simple indexed scan was competitive. A [second experiment](../benchmarks/interval_grid.json) varied the number of wide windows using prefixes of the same query list. For two questions a fresh sweep still won. At three questions the blocked index took 8.55 milliseconds against 9.43 for direct sweeps. That crossover depends on the data and the query order.

Run `python3 -B benchmarks/intervals.py --time-direct` and `python3 -B benchmarks/interval_grid.py` from the checkout. The [first run](../benchmarks/intervals.json) used five timed rounds and the second used seven. Both shuffled method order after generating the inputs. The [guide](../docs/intervals.md) shows how to try a CSV file.
