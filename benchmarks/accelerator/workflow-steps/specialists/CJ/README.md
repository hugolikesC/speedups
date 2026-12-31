# Forecasting paper movement by printer batch

The specialist uses the return-label printer layout. Every setup route reaches a repeating batch within two actions. Charging those actions directly also handles forecasts starting mid-label. Short forecasts finish by stepping through at most six actions.

Each ordinary batch occupies consecutive states. Print movement is at least 76 millimetres, presentation advances 6 to 16 millimetres, and retraction is negative. These ranges locate the next retraction. Checking every third state then finds the link back to the first label. The one-state and two-state layouts already describe complete cycles.

A prefix sum records signed movement before each phase. Dividing the starting offset plus remaining actions by the period gives the wrap count and final offset. Each wrap adds one batch total. The difference between the two prefixes handles partial labels exactly.

A batch has at most 66 phases. Sparse requests cache by reached phase. Denser requests share a record across the entire batch. Work and storage are linear in states plus requests.
