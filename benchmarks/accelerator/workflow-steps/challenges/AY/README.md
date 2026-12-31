# Walks with disconnected unused states

A batch may touch only a few states in a large workflow. Building a complete index can cost more than following the five transitions in the short batch. An empty batch needs no traversal.

Two cases keep the same five requested states and ordered queries. The other 5,195 states form either a long chain ending at a fixed point or one large ring with different costs. Neither component can affect any answer.

Another case puts a tail on odd labels among isolated fixed points. Requests stop immediately before, at and after entry into a cycle with zero net cost. The remaining cases test a negative fixed charge, opposite cycle totals and merging paths.

Expected values follow from explicit sums or telescoping differences. The check independently traces repeated states, then removes unused components and verifies every answer again under compact numbering.
