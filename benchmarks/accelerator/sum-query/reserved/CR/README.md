# Water saved by shorter irrigation runs after rain

A nursery wants to estimate how much water its rain overrides would save across a sample of days. Each run records its ID, valve circuit and normal start and stop minutes after midnight. An override gives the run ID, rainfall cutoff and replacement start and stop times. Equal times cancel watering. A day records its ID, preceding rainfall and low and high temperatures. Rain uses tenths of a millimetre. Reaching the cutoff activates the override.

Several beds can share a circuit. Each bed lists its ID, circuit, drip line count and outlets per line. Its audit gives the bed ID, capped and clogged outlet counts and flow in millilitres per minute per working outlet.

The sum measures saved millilitres. It assumes fixed flow, disjoint faults and unchanged planting throughout the replay.
