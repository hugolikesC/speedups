# Commanded force during a vibration test

A machinery test fixture has two actuators on the same axis. Each record commands a signed force in millinewtons from its opening tick until its closing tick, excluding the latter. The histogram reports how many recording ticks the combined command spends at each force.

The controller alternates direction in rectangular pulses. It holds a frequency for four to twelve cycles, then changes the period. Shorter periods alternate with longer ones across successive sweeps. Force tapers at the ends of each run. The second actuator can reinforce or oppose the first with a small delay. Quiet intervals separate runs.

The export can end midway through a pulse pair. A common clock rounds boundaries and can collapse brief pulses at coarse resolutions. The dense reference is for short timelines. The model describes programmed commands and omits fixture dynamics, sensor noise and actual vibration response.
