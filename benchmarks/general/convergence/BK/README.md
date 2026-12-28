# Restoring a customer service routing rotation

A service desk distributes new assignments in round-robin order. Chat has
eight slots, email has five and callbacks have three. A log extract starts
with the next slot in each channel. The final state tells the dispatcher
where to resume all three rotations.

Slots are numbered from zero. Encode the three next slots as
`chat + 8 * email + 40 * callback`, an integer from 0 through 119.
Event codes 0, 1 and 2 assign one chat, email or callback respectively.
Only that channel advances, wrapping to zero after its last slot. Event 3
starts a new shift with all three rotations at zero. An empty log preserves
the starting state.

For example, starting at 119, process the events 0, 2, 3, 1, 1, 0.
The handover clears the earlier assignments. Two emails and one chat
leave the next slots at 1, 2 and 0, giving state 17.

## Workload and implementation

Each seed produces 64 independent extracts with 512 to 1,792 assignments
each. Full shifts contain 900 to 1,500 assignments. The first shift can
already be underway and the last can be incomplete. The mix of channels
varies by shift. An extract can have no handover at all.

The specialist searches backward for the last handover. It counts email
and callback events in the remaining suffix and obtains chat volume by
subtraction. The three counters advance independently, so their order
within that suffix cannot affect the final state. The code uses indexed
byte searches and counts without copying the suffix. It needs constant
scratch space per history plus the ordered answers. Without a handover
the searches and counts cover the entire history.

This shortcut assumes exactly the stated transition table. Shared staff,
conditional skips or a requirement to recover individual assignments
would need a different model. Run `python3 -B check.py` with Python 3.10
or later to compare the final states with chronological replay.
