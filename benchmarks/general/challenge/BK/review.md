# When a splice can repair a packed scan

The useful condition is that each old suffix state determines its new
state. For weekdays, duty masks and tile orientations, write the old
boundary state as u and the new one as v. An unchanged suffix product t
formerly emitted u·t. Left multiplication by v·u⁻¹ gives v·t, even for
noncommuting tile commands. The competitor therefore builds tables on
demand for at most 6 weekday shifts, 15 roster masks or 7 nonidentity
orientations per call. Different boundary pairs share a correction.

The initial scan and long insertions use packed integer lanes in blocks
of at most 4,096 bytes. Each shift doubles the prefix length represented
in each lane. Weekday sums fit within four bits before reduction. A tile
reflection negates the next turn, which toggles the second rotation bit
only for odd turns. Short edits use scalar updates.

**The main limit is information loss.** A lowered peak can expose
arbitrarily many samples hidden by the old maximum. Instead of falling
back to a Python transition per sample, the competitor searches for the
first occurrence of each higher level in descending order, restricting
each search to the still unresolved prefix. This takes at most 15 native
searches per revision. A wide level range or frequent edits near the end
could make repeated searches unattractive.

Correction tables transfer to small reversible state machines. Full
trace materialization, suffix copying and translation still move bytes.
Packed scans also incur setup and multiple passes. No timing result is
implied.

Run `python3 -B check.py path/to/trial.py` to compare complete ordered
traces and exact result types, including saved answers after later calls.
