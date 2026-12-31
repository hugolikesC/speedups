# Load durations from a narrow window of changes

Each event adds its weight at the start and subtracts it at the end. Between changes the load is constant. The sweep credits each positive span to the preceding load before applying the combined change. Equal endpoints and cancellations therefore create no extra duration. Sorting the totals gives one pair per observed level.

For n events a difference array uses at most 4n + 1 slots. On longer timelines the solver checks whether the interior endpoints fit that window. It counts events starting at zero in the initial load and measures both outer spans by subtraction. A wide window ends the probe early and triggers a sparse sweep over sorted endpoint keys.

Space is O(n + 1). Time is expected O(n log(n + 1)) with ordinary dictionary probing. If timestamps or possible loads reach Python’s integer hash modulus, sorting edges and spans avoids systematic collisions. The window cutoff bounds storage and may cost an extra pass.
