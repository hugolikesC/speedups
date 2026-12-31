# Staffing a river ferry timetable

A ferry operator wants the number of ticks spent at each staffing level, including overnight idle time. A vessel crew stays aboard for several crossings. Terminal workers help with boarding and unloading. At each turnaround, unloading ends when boarding starts. Commuter peaks require an extra boarding worker. Some groups book additional help and later cancel it, creating equal and opposite entries.

The generator divides the requested records evenly across days, with at most 144 entries per day. Departure waves favor mornings and evenings. Each day has a common timetable adjustment. Short relief assignments fill gaps in the record count.

Each interval counts people from its start up to its exclusive end. Minute boundaries round down to whole ticks on the supplied horizon. Coarse timelines can collapse short tasks. These synthetic rosters omit individual availability. The direct calculation allocates a change array and visits every tick, limiting it to small horizons.
