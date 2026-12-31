# The first step on a cycle

A walk pays for the state it leaves. After exactly the tail length it has reached the cycle and paid only for the tail. Charging the entrance too early can hide a million-unit jump when adjacent charges cancel.

Every queried start has requests at the entrance, one step later and, where possible, one step earlier. The cases include a cheap three-state walk, a ring with zero net cost, a long descent to a self-loop and two paths merging just before the ring. Other cases vary entry positions, align first repeats across disconnected components and put nearly all charges at the ends of a long lap.

The final walk returns to its entrance at exactly 10¹⁵ steps. The checker locates cycles by removing incoming trees and verifies ordered replies independently by doubling transition lengths.
