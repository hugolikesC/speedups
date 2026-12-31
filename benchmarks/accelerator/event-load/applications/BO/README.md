# Power demand from aquarium display pumps

A facilities planner wants the time spent at each combined electrical load across aquarium water displays. Each record gives a start tick, an exclusive stop tick and a change in watts. The result counts ticks at each net wattage, including idle time.

Three to eight pump banks share gallery hours. Each bank logs its main run, a reduction during a talk, four separate jet demonstrations and a transfer pump run after shutdown. The first two banks start demonstrations together. Other banks stagger them. The reduction stays inside the main run and leaves positive demand.

The log continues across days until it contains the requested records. The last bank may be incomplete. Boundaries in seconds round to the nearest tick across the full days, so short events can disappear at coarse resolution. The model excludes motor startup spikes. The direct calculation uses one difference array entry per tick plus an end marker.
