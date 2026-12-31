# Count lighting demand directly from console tracks

The first track alternates front washes and negative dimmers. Binary search on odd positions counts the dimmers. The first focus interval distinguishes an early rim cue from a trailing wash. Ambiguous rounding and very short exports use a sparse sweep.

Each rim cue sits four clock units inside both ends of its wash. Adjacent washes overlap by at most four units. Assign the overlap to the earlier scene, then split the remaining time among wash alone, rim lighting and focus. The dimmer and spotlight share boundaries unless the export cuts off the spotlight.

Accents follow focus. Each lasts one original clock unit, so no integer boundary splits it. Monotone rounding preserves containment. Transfer each pulse duration to its brighter level.

Large exports use a table through 8,960 watts, covering two maximum washes and one accent. This method depends on the console's track order and timing rules.
