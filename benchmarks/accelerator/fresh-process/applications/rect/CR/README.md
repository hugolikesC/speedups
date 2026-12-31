# Reviewing voltage sensor calibration

A bench applies uniformly random signed 24-bit reference codes in steps of 250 nanovolts. Each row records the reference voltage and the sensor reading minus that reference, both in nanovolts. A run has a fixed gain error and an offset that drifts linearly. Independent triangular noise varies each reading.

The count and summed error let an engineer estimate mean bias within a voltage band. Most requests cover at least half the run and a quarter of the voltage span. Some snap to observed values, select all voltages or capture empty and reversed selections. Both upper bounds are exclusive.

The model omits saturation, settling delays and temperature cycles.
