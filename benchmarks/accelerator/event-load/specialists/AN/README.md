# Settling wagon differences in timetable order

Relative to train arrival, adjusted readiness ranges from 3 to 264 minutes. Slot rounding, a possible second departure and the timing adjustment put both handoffs between 24 minutes before arrival and 623 minutes after it. At most seven groups share a train. Groups 168 records apart are separated by at least 24 arrivals spaced at least 27 minutes apart. That gives 648 minutes. Rounding to reporting ticks preserves their order.

The sweep combines equal boundary changes in blocks of 4,096 records. No unseen handoff precedes the stop 168 positions before the block boundary. Keep that tick and later changes pending. Each finalized gap contributes its duration to the preceding load.

The timetable bounds the pending set. Short windows use a bounded difference array. An unexpected backward step triggers a global sweep.

Run `python3 -IBS -bb check.py workload.py` with the designated generator as the argument.
