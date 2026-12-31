# Simultaneous changes in signed load

At a shared boundary, every ending interval stops and every starting interval begins. If their signed sums agree, the existing level continues. Counting rows alone can miss a change. Intermediate levels reached while processing a single boundary have zero duration.

The first two examples track a handoff and a partially cancelled negative load. Other cases cover continuous cancellation, repeated levels separated by gaps, and an empty timeline. A chain of 48 adjacent blocks carries seven units except for one corrected tick.

Two long timelines test a one-tick peak near a power of two and a negative load beyond signed 32-bit range. The latter exchanges 2,200 rows for 4,400. The checker independently sums active contributions between distinct boundaries and verifies the signed integral. Only short timelines use individual ticks.
