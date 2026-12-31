# One-way links between directed rings

A ring lets every member reach every other member. A single bridge
can carry traffic to a second ring without providing any route back.
Treating connected vertices as interchangeable can therefore give a wrong
answer. Most requests come in reversed pairs to expose the difference.

The fork cases start with two branches that meet downstream. Adding one
return link from the meeting point to just one branch makes 15 more
ordered vertex pairs reachable. The other branch still cannot be reached
from the meeting point.

The larger graphs interleave vertex numbers and include duplicate self
loops. They contrast two large rings, a deep chain of small rings and a
series of forks where siblings share destinations but cannot reach each other.
