# A workshop picking board from complete snapshots

A community workshop exports its request board as bytes after each edit.
The coordinator needs to know how many material requests still lack a bin
or tool booking, what the latest request lacks, and which action to take.

Only a two-byte command at the beginning of a line has meaning. An LF
starts a new line, so CRLF also works. The rest of a command line is an
optional label. The board records confirmations and withdrawals. It does
not check the contents of a bin or resolve booking conflicts.

* `M|` starts a material request with both assignments missing.
* `B|` confirms a bin location and `T|` confirms a tool booking.
* `b|` withdraws a bin and `t|` withdraws a booking.

Assignments affect the latest request only. Repeating one has no extra
effect. Stray assignments before the first request, partial commands and
other lines are ignored. There need not be a final newline.

Each answer contains the unfinished count, a tuple of missing assignments
in bin then tool order, and an action. Without a request the middle value
is `None` and the board is idle. Review earlier requests if any remain
unfinished. Otherwise finish the latest request if necessary, or release
the batch.

## From one edit to a decision

The direct path splits each snapshot into lines and counts incomplete
requests as they close. The integrated path builds a weighted scanner.
It adds one at each new request, subtracts one when the last missing
assignment arrives, and adds one if a completed request reopens. Thus
the running total includes the active request. The terminal state also
identifies its missing assignments, which distinguishes an unfinished
earlier request from an unfinished latest one.

After the initial scan, `bounds` finds the longest common prefix and
disjoint suffix. Replacing the remaining middle with `scan.edit` gives
the exact new snapshot with a minimal single splice. No line expansion
is necessary. Changing `T?loom` to `T|loom` replaces only the delimiter.
The scanner remembers the pending T. Conversely, removing the newline
before a valid command can turn that whole command into label text.

The local stream edits individual assignments and adds requests. The
turnover stream replaces whole boards. Finding the splice still compares
bytes. Distant changes can leave a large middle to scan, and a new entry
state can prevent suffix reuse. Table construction and index maintenance
can also outweigh the work of a fresh split.

Run `python3 -B -S check.py` with the supplied package on the Python
import path. The check exercises both streams, all command and status
combinations, partial headers and edits crossing a long unchanged suffix.
It reports replacement lengths after the initial snapshot. These lengths
exclude discovery and any unaffected bytes the scanner must revisit.
