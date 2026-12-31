# Combining battery charger transitions

A charger switching from −60 to −30 watts changes net draw by +30 watts. The solver holds each departure until it sees the next start. When the times coincide, one difference captures both changes. Otherwise the original event triple doubles as a start marker. Departures at shift end cannot affect any reported tick.

Sorting markers by time groups simultaneous changes across packs. The previous power applies throughout each intervening gap. Equal timestamps contribute no duration, so their internal order is immaterial. The last gap retains the actual power when a phase runs through closing.

Short ordered schedules can be tallied directly after checking for overlap. Coarse shifts combine changes in a table when the horizon is at most four times the event count and at most 65,536. For n events, expected time is O(n log(n+1)) with ordinary dictionary costs and space is O(n+1).
