# Tracking parcels around sorting conveyors

A parcel awaiting a chute assignment stays on a circulating belt. Each numbered sensor marks the start of one segment. A tracking request names the current sensor and how many segments to follow. The reply gives the arrival sensor and the accumulated delay in milliseconds against a timetable of 500 milliseconds per segment. A negative answer means an early arrival.

Each sorter has its own circuit and a slower identification station. Short feeder lines merge into that circuit or into earlier feeders. A merge adds delay, while straight feeder segments run ahead of schedule. Most queries start at induction points. Others track parcels already in transit.

Routes and segment durations stay fixed across requests. The model omits congestion, changing diverters and parcel removal. Very long forecasts exercise repeated circulation under those assumptions. They do not represent typical parcel residence times.
