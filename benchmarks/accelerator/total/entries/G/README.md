# Two-stage reuse with runs and a sparse grid

Callbacks must be pure, total and independent of identity. Each stage takes one exact key type, either integers, strings or bytes.

Batches below 16 items run directly. Larger batches compact raw and prepared keys separately. Constant keys need one call. Matching neighbors suggest long runs, so the method records exact run lengths and can merge recurring run heads.

Otherwise each stage samples a sparse grid and fills two cells at staggered positions. A shifted copy spanning a cell must match a grid point. A sampled repeat triggers a dictionary, kept only if it eliminates at least a quarter of the calls. Expansion restores the original order.

Distinct keys still incur sampling and intermediate storage. Preparing integers 0 through 2,047 modulo 1,408 hides every duplicate from the second sample. All 2,048 finish calls remain despite 640 repeated keys.

Run `python3 -B -S check.py` to verify.
