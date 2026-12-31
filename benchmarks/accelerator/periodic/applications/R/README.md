# Tagging time-lapse frames with conveyor events

A camera replays a synthetic conveyor cycle. The gap between frames is shorter during the busy phase than during the quiet phase. Each phase ends with one frame. The initial counters include events still waiting when the camera changes settings.

One tick is one second. Whole sensor events arrive at its start. Every pending event accrues one second of waiting, including new arrivals. A frame at the end of the second takes the entire batch, records its delay and clears both pending counters.

The state lists frames taken, pending events, pending event-seconds, events on the most recent frame, total tagged events and total tagged event-seconds. Each period clears the backlog twice, so pending values stay bounded and cumulative totals grow linearly. The repeating log excludes missed frames and fractional arrival times.

Run `python3 -IBS -bb check.py` to compare the direct loop with matrix updates and independent timestamp accounting.
