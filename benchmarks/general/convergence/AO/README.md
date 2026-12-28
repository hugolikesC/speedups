# Resuming round-robin customer service dispatch

A service center assigns incoming chats to eight teams and email tickets
to six teams. Each channel has a fixed rotation. To resume dispatch after
importing a log, the center needs the next team in each rotation. Each
history has its own starting positions and records only the channels of
completed assignments.

## State and events

Team indices start at zero. State `8e + c` records the next email team e
and the next chat team c. A chat dispatch (byte 0) advances c modulo 8.
An email dispatch (byte 1) advances e modulo 6. Each event leaves the
other rotation alone. An empty log preserves the initial state.

For example, state 47 means email team 5 and chat team 7 are next. The
events 0, 1, 0, 0, 1 advance chat three times and email twice. The next
teams are email 1 and chat 2, encoded as state 10.

Each event permutes all 48 states. Applying any common sequence therefore
keeps distinct starting states distinct. Even a long suffix cannot
determine the final state without the earlier rotation positions.

## Inputs and specialist

Each seed generates 32 independent daily logs of 1,900 to 2,950 dispatches.
The opening period favors the email backlog. Chat accounts for a larger
share during peak live traffic and the afternoon, then drops near closing.
The model varies volumes, event order and starting positions.

The two advances commute. The specialist reads the width of the state
grid from the email successor of state zero and derives its height from
the table length. It counts chat bytes once per log, obtains the email
count by subtraction and adds both counts modulo their rotation lengths.
It returns one plain integer per log in input order. Work is linear in
total events plus history count. Only the answer collection grows with
the number of logs.

The shortcut assumes the stated grid encoding, exactly two dispatch
channels and fixed rotations. Staffing changes or routing by current
workload would require different rules. Counts alone cannot reconstruct
which team received each assignment.

Run `python3 -B check.py` with Python 3.10 or newer. It compares the
specialist with chronological table replay on both seeds, every starting
state and binary log up to six events, empty inputs and longer edge cases.
