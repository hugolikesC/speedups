# Passenger transfers by inbound service type

A timetable records local, commuter and intercity runs on a circular corridor. Each run calls at one to three transfer stations an hour apart. Commuter services favor peak hours. Recording ends after the requested number of calls and may cut the last run short.

Each transfer key combines a station and an hour. Arrivals precede the hour by three to ten minutes. Connecting trains leave four to fourteen minutes after it. The 10 pm arrivals have no onward service. Demand and time of day determine how many departures share each key.

Each match selects a run, call, departure and one car on each train. Both trains use a common formation catalogue. Weights count pairs of passenger doors, with baggage cars contributing zero. Four departures and eight cars per train allow at most 256 combinations per call. The model omits delays, platform distances and seat availability.
