# Checking home temperature probes

Each root row records a signed temperature change, home, room trial and installed probe. During heating or cooling, room probes share a common temperature trend with individual biases and reading noise. Each trial pairs every probe reading with every reading from a portable meter. Repeated identical observations count separately.

Probe profiles and meter certificates supply candidate gains in tenths of a degree per tick. A probe profile also selects bench tests for its manufacturing lot. Each combination contributes the product of both temperature changes, both gains and the bench confidence weight to the home score. Opposite trends subtract. Zero confidence preserves the count.

Each reading has one to three reference readings, one to three profiles, up to three tests per profile and up to two certificates per reference. This gives 1 to 54 combinations per reading. The model compares all retained calibrations and ignores revision dates, nonlinear responses and installation changes.
