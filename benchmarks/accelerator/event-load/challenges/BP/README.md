# When no time passes

An empty horizon has no observed loads, even with 102 events. On a positive horizon every tick counts. If every event has zero length, the entire duration belongs to load zero. Simultaneous starts and ends leave no time for intermediate loads.

The single tick combines −10 and 4. The handoff combines two separate spans at load 5. Near the maximum horizon, opposing events leave only seven nonzero ticks and a signed integral of −1. Repeated full spans push both loads above the signed 32-bit limit. The final case repeats a seven-tick pattern thirteen times.

The checker sums the events covering each span between consecutive distinct endpoints. It checks small examples tick by tick and compares every histogram’s integral with the signed event areas.
