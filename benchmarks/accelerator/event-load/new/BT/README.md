# Delivery totes in motion against the dispatch plan

A depot compares the number of totes actually travelling with the number expected on the road. Each leg contributes a negative count during its planned travel interval and a positive count during its observed interval. Matching portions cancel. A positive level means more cargo was moving than scheduled. Zero includes both quiet periods and matching activity.

Routes leave in three waves. Each carries a manifest for four to thirteen stops, with fewer stops possible on the final route. Deliveries reduce the load. Unloading time separates legs. Early departures, traffic delays and variable handling times shift subsequent legs. An odd final record represents an unscheduled delivery.

The horizon divides a synthetic day into equal ticks sampled at their centres. Short trips may disappear at coarse resolution. The direct histogram needs storage proportional to the tick count. Routes omit collections, diversions and missed stops.
