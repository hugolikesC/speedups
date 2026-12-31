# Staffing a ticket counter through a sales rush

A venue books staffed ticket windows in fifteen-minute slots. The first
slot has index zero. In a session of n slots, the demand score at index
x is (x + 1)(n − x). It rises to a central peak and falls symmetrically
as the queue clears.

Two thresholds set the number of windows. The venue opens additional
windows when demand reaches the busy threshold and more at the rush
threshold. Each threshold is a percentage of the peak score rounded up.
The higher tier takes priority if rounding makes them equal.

The staffing contractor charges cents per window per slot. Evening rates
apply from a separate changeover slot. The total includes all staffed
windows across the session. The seed sets staffing levels, thresholds,
rates and changeover. This synthetic plan ignores shift minimums and
unexpected arrivals. Very long sessions test arithmetic limits.
