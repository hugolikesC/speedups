# Registration checks for preprinted labels

This application uses the **point** operation from trial CS. A press adds
text to a strip of preprinted labels. Each field has its own clearance above
and below the intended baseline. An inspector estimates two signed errors
in micrometres for each pass.

* x is the extra feed per label pitch.
* y is the vertical displacement at the first label.

At field j, starting at zero, displacement is y + jx. With downward
displacement positive, the two rules are jx + y ≤ clearance below and
−jx − y ≤ clearance above. A pass qualifies only if every field fits,
including exact contact with a boundary. The model assumes uniform pitch
error within a strip and ignores local stretching. A result is one Boolean
per pass in the original order.

## Traffic

Each case generates a fixed form with 10 to 13 fields and clearances
from 180 to 430 micrometres. The points describe alignment parameters.
The constraints come from individual field margins, unlike the edges of
a map region.

* **Ordinary** polls twelve print lines for 32 to 39 rounds. Feed error
  varies slightly around each line's setting. Rethreading occasionally
  changes the starting offset.
* **Adverse** tests new stock on four rolls. Each roll uses 21 feed
  settings and five starting offsets in randomized order with measurement
  variation. Successive passes on one roll can violate different margins.
  The wider range also gives the specialist more distinct pitch values.

## Specialist

For a fixed pitch, each pair of rules defines an interval of allowed
starting offsets. The intersection is another interval, possibly empty.
On a new pitch, the specialist checks the first and last fields before
computing the full intersection. It saves only complete intervals and
discards them after the call. A different starting offset always gets
its own membership test.

For N passes, F fields and D distinct pitches that reach the full
intersection, work is O(F + N + FD) with ordinary dictionary costs.
Working space is O(F + D) plus the output. Short forms, few repeated
pitches or frequent early failures can make the extra work unnecessary.
The specialist checks the paired rule format and uses a direct scan for
other layouts or operations.

Run `python3 -B check.py /path/to/trial.py` with Python 3.10 or later.
The check compares all four functions and independently accumulates the
displacement one field at a time for both generated cases.
