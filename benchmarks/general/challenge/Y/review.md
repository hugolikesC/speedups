# Dispatching shared changes in slot order

The reusable case is a group of channels following one deterministic rule
from the same origin. A clip, reward ladder or pack policy may then advance
once for many recipients. Every notification still needs its own output
position. Heavy reporting and different reset times limit the savings.

The competitor compiles initial rule membership into a slot projection with
`operator.itemgetter`. It fuses the state, next boundary and notice arithmetic.
A single changing group emits directly from its ordered IDs. For simultaneous
changes, the projection expands group notices to physical slot order. A
separate Boolean mask preserves genuine frame-zero notifications. Native
`compress` and `zip` assemble the output, including duplicate IDs. Each
replacement gets a separate track. A split may rebuild the projection in
linear time. Once tracks exceed half the slot count, processing continues
in slot order. No step consults future edits.

Across both seeds the first three jobs produced 8,369 events. Of 461
event-bearing rows, 263 changed several but not all groups. Those partial
rows alone required projections of 12,160 slot positions twice, once for
flags and once for notices. The submitted implementation instead walks
slots in Python on simultaneous changes. The tradeoff depends on projection
allocation, iteration costs and event density. In the two high-churn jobs
only 386 of 1,632 events used grouped dispatch.

A counterexample to permanent splitting resets eight players on the same
ladder without advancing progress. All still share an origin. Over 64
subsequent level crossings the submitted grouping evaluates 64 transitions
while the competitor evaluates 512. Both emit 512 ordered notices.

Run `python3 -B check.py PATH_TO_TRIAL_PY` to compare all four implementations
against per-slot simulation, including exact nested types and retained replies.
The checks cover both seeds and 265 additional jobs. Counts do not establish
an elapsed-time advantage.
