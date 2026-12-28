# Will the rehearsal fit the stage booking?

A theatre receives a complete timeline export after each revision. The stage must start and finish bare. The crew can change the set during notes, but any work still outstanding when a passage begins delays that passage. The planner needs to decide whether to keep the booking or shorten the rehearsal.

## Timeline and answer

The payload pairs the booked seconds with a tuple of byte snapshots. Each byte schedules five seconds. An active tick requires bare floor (`A`), a bench (`B`), a cafe setting (`C`) or a desk (`D`). A dot schedules notes with the stage free. Only consecutive notes immediately before a passage can cover its change. Leading notes can cover the initial preset and trailing notes can cover clearance. An empty timeline needs no time.

The following synthetic change allowances are in five-second ticks. Read from the row to the column.

| From | A | B | C | D |
| --- | --- | --- | --- | --- |
| A | 0 | 6 | 9 | 12 |
| B | 4 | 0 | 11 | 14 |
| C | 8 | 13 | 0 | 12 |
| D | 10 | 15 | 13 | 0 |

Each reply gives extra seconds before passages, extra seconds to clear the stage, total occupied seconds and a boolean indicating whether the total fits. Scheduled notes already count toward the total. Finishing exactly at the limit is allowed.

For example, `B....C` requires six ticks to set the bench and seven more to complete the change to the cafe after four ticks of notes. Clearing the cafe adds eight ticks. Including six scheduled ticks, the stage is occupied for 135 seconds. Replacing only the opening bench with a desk changes the allowance at the unchanged cafe cue. The new total is 175 seconds.

## Processing revisions

The ordinary implementation groups consecutive equal bytes and charges one change per active run. The integrated implementation builds a weighted scanner inside each call. Its 64 states combine four layouts with zero through fifteen ticks of available notes. Longer pauses cannot cover any additional work. Each active byte charges the uncovered part of its change, sets the new layout and consumes the note credit. The terminal state determines the remaining clearance.

The first snapshot initializes the scan. For each later pair, `bounds` keeps the longest common prefix and then the longest nonoverlapping suffix. The old offsets and the corresponding slice of the new snapshot go straight into `edit`. This is a minimal single replacement, including insertions and deletions. The scan can reuse a suffix when its incoming state agrees with a saved traversal. It must account for any changed state at the splice boundary.

Local revisions adjust one passage, note interval or closing discussion in a draft. Turnover replaces the whole plan with independently estimated passages. Both use a 210-minute booking. Table construction, comparing snapshots, copying replacement bytes and maintaining the scan can dominate short plans. Widely separated edits can also put a large unchanged region inside the replacement.
