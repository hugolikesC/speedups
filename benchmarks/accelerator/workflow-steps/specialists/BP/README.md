# Forecasting metering rounds

Each district has one circuit and up to two verification streets that feed it directly. A street has at most 20 stops. A district takes at most 240 stops plus a final remainder of at most 39. These limits let a small batch use a sparse index and guarantee that every 20-step walk reaches a circuit.

Short forecasts walk directly. For longer requests the solver appends previously unseen stops to an array and records cumulative seconds. The first repeated stop identifies the circuit. A later run can join a street already indexed. At that join the solver aligns the new run’s positions and cumulative seconds with the older run’s coordinates.

Within a run, subtracting prefix sums excludes the destination. Once on the circuit, integer division counts complete laps and locates the remaining stop. Short crossings can still end on a verification street, so the solver walks their remaining steps. Work and storage are linear in stops plus requests.
