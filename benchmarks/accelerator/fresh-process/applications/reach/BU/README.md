# Import paths across a layered source tree

A maintainer asks whether one module imports another, directly or through
other modules. Shuffled vertex numbers hide the architecture. Up to eight
layers sit above one shared runtime, with wider service layers in the
middle. Every module above the runtime imports from the layer below.
Most extra imports favor nearby packages. Occasional peer imports can
form cycles.

The shuffled questions mix four cases in roughly equal numbers. They
check direct imports, trace longer chains, probe other possible dependencies
and test for upward paths, which these import rules exclude.

Every module reaches the runtime. This model excludes isolated projects,
long chains and cycles spanning multiple layers.
