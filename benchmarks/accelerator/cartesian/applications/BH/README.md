# Combining dense calibration matrices

A spectrometer applies two fixed linear transforms A and B to every batch X in a run. Compare forming (XA)B for each batch with forming AB once and reusing it. The signed result sums separate work minus combined work across all catalogue combinations. Positive values favor combining the transforms by operation count.

The four independent choices are the run schedule, input bands, intermediate components and output bands. Each schedule couples batch size to a frame budget. Axis records omit some nominal channels. Every dimension rounds up to the same tile multiple.

Each dense dot product counts one multiplication per padded entry and one fewer addition. The model excludes data movement, fusion and rounding differences. It assumes no nonlinear step between transforms.
