# Scheduling furniture finishing bays

A furniture shop repeats a list of cabinet panel batches in each finishing bay. A state is the next work ticket. Each step completes one ticket and adds its planned duration in seconds. A request returns the next ticket and the total time the bay was occupied.

A cold start includes setup and a sample panel. A shift restart takes a shorter path to the same approval step. Production then repeats without another startup. Batches vary in panel count. The finish determines the number of coats and the waiting periods. A short final ticket can combine several operations. Small schedules can start directly in production.

Starting points include both startup paths, batch boundaries and work already in progress. Bays run independently. The model charges waiting time to the bay and omits breakdowns, staffing and shared drying space. Long horizons represent repeated schedules.
