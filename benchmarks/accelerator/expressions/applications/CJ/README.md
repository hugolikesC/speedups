# Factory dispatch before a freight cutoff

A factory compares ways to deliver each sealed carton to a regional depot. Four production lines pack different weight ranges. A shuttle accepts a carton through its closing minute. After unloading at the hub, the carton must be ready strictly before the connecting gate closes. Each departure has one to three broker quotes matched by run number. Times are minutes from the start of the packing day and can extend beyond midnight.

Each production line gets a count of feasible carton, shuttle, departure and quote combinations. The total is the shipping allowance left in cents after pickup, handling, booking and both per-kilogram rates, plus any broker credit. Elapsed time costs another cent per minute. Negative balances indicate overruns.

The ratio of total to count gives mean headroom per feasible option. Cartons with more options contribute more. The model assumes available space and ignores competition for capacity.
