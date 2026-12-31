# Replaying a parcel ejector controller

A reusable carrier moves from a loader to a chute, releases a parcel and returns empty. A state identifies the next controller action. Each transition charges the departing action’s elapsed microseconds at millisecond resolution. A replay reports the next address and total elapsed time.

Separate sorting cells have different belt speeds and local address layouts. A carrier already assigned to an alternate chute follows its approach, fires the ejector and retracts it. These routes share a collector belt and merge into the ordinary return path. Subsequent parcels follow the standard cycle. Small controllers combine actions.

Requests favor loaders, alternate approaches and ejector triggers, with occasional arbitrary checkpoints. Durations are chosen after the starts. The model assumes a fixed dispatch plan and serial actions. It ignores jams, simultaneous carriers and queueing delays. Extreme replay lengths exercise arithmetic beyond a practical shift.
