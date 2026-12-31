# Staffing gaps at a courier depot

The depot compares staff on duty with simultaneous labour requests. A positive balance counts spare workers. A negative balance shows how many extra workers are needed. The histogram reports the duration of each balance in ticks. Zero combines fully assigned periods and idle time.

The generator spreads records across days with up to three overlapping eight-hour shifts. Each shift adds workers. Staggered meal breaks temporarily remove part of the crew. Incoming parcel cages generate overlapping requests for unloading, sorting and staging vans. Larger consignments need more people and longer processing. Weekend shifts typically receive fewer cages and have fewer staff.

The timeline divides the calendar into equal ticks. Rounding boundaries can hide short tasks at coarse resolutions. Requests end at their stated times even during shortages, so there is no backlog. The direct calculation scans every tick and suits short horizons.
