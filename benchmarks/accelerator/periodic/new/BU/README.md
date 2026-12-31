# Tracking a ration change on a barn conveyor

An auger meters feed in pulses. Three conveyor pockets still hold the previous ration when a new feeding schedule starts. Each tick prepares a dose for the bunk section due three ticks later. The occupied stalls and the recipe for that side determine the metering time. After metering and travel, the outlet empties into the selected north or south bunk, the pockets advance and the fresh dose enters.

The state records inlet, middle and outlet contents in pulse equivalents, total pulses metered, north and south deliveries, accumulated pulse-seconds on the conveyor and elapsed seconds. The counters include priming. Each interval adds its duration times the three opening contents to the pulse-seconds.

A pocket holds at most 192 pulses and leaves within three ticks. The counters never affect loading, so composed coefficients grow at most linearly. This model assumes constant pulse yield and no spillage or jams.
