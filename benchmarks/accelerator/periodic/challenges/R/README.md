# Keeping offsets in order when squaring an update

For an update `A*x + b`, the square adds `A*b + b`. The first offset passes through the original linear map. Swapping identical copies of the update cannot reveal an order error. The twins case instead combines equal linear parts with different offsets. Reversing those steps changes only the translation.

Run `python3 -IBS -bb check.py` to compare eight schedules against direct simulation and homogeneous matrices. Each case detects reversed offset coordinates, transposed multiplication and premature use of the squared matrix. Two partial periods also detect applying the remaining translation before the complete periods.
