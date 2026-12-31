# When a bias equals a live counter

An affine update adds a fixed offset to each row. The offset can equal an initial counter or the value entering a later phase. Replacing it with a reference to that counter can pass the first tick and fail as soon as the counter changes.

These examples separate a live one from the constant used in matrix composition, split initially equal counters and reset a field while another row reads its old value. The largest schedule reflects one coordinate per step. Stopping partway through a pass exposes errors in both phase order and offset propagation.
