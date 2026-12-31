# Following a moving delay tap

A delay simulator tracks the gap between writing and reading an audio
stream. Its five fields are the delay in samples, the absolute read
position, samples per block and the next two changes in delay. Each
tick represents one completed block.

The writer advances by the block size. Increasing the delay by two
samples therefore advances the reader by two fewer samples. The sum of
the read position and delay always gives the write position.

Starting with changes a and b, the simulator applies a, b, then their
negatives in order. Four blocks restore the delay and both changes.
The delay varies by at most six samples from its initial value. The
reader advances linearly over complete cycles, so all generated values
and transformation coefficients fit within 59 magnitude bits through
10¹⁵ ticks.

This tracks positions only. It omits buffer wrapping, interpolation
and audio processing.
