# Waiting hall occupancy between coach connections

A coach terminal wants to know how many minutes its hall holds each passenger count, including zero. The observation window starts at six in the morning. Each group counts from entry up to its exit minute.

The timetable has 32 half-hour service periods each day. Several feeder coaches can unload in the same period. Commuter peaks bring more coaches and larger groups. Local passengers walk out in two to six minutes. Connecting passengers need three minutes to reach a gate. Their two lines board at minutes 12 and 23 of each half hour. A late arrival can add half an hour of waiting.

The ledger ends after the requested number of groups, possibly partway through a coach. Departures are clipped to the observation window. The model assumes available seats and fixed walking times. The dense reference implementation is for short windows.
