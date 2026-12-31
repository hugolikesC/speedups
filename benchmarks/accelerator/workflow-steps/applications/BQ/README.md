# Forecasting warehouse cart arrivals

A cart follows a fixed circuit between a packing dock and picking stations. Carts entering service travel along launch spurs that merge into shared aisles before reaching the circuit. Each hall has its own route. Scanner numbers identify waypoints independently of their order along a lane.

One step covers service at the current waypoint and travel to the next scanner. The timetable allows 20 seconds per step. Subtract that allowance from service and travel time to get the signed cost. A dock handoff typically runs late while a clear spur can recover time.

Each query starts on schedule and returns the final scanner and accumulated seconds of delay. Negative totals indicate early arrival. Most forecasts start at launches or docks. Routes and service times stay fixed, so the model excludes congestion, changing orders and interaction between carts.
