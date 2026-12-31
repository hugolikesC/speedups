# Rolling backdrop positions between frames

A side-scrolling scene repeats three strips of artwork. Clouds move slowly, hills move twice as far and nearby trees move four times as far. The renderer needs both the previous and current horizontal positions to interpolate frames between simulation ticks.

One pixel equals 256 subpixels. The strips start at whole-pixel offsets within widths of 1,920, 1,536 and 1,024 pixels. A positive camera speed moves the artwork left. Each tick adds the fixed ramp to the speed before shifting the layers. Speed is in subpixels per tick and ramp in subpixels per tick squared. The camera can stop and reverse.

After t ticks the clouds have moved left by t times the initial speed plus the acceleration times t(t + 1)/2. Through 10^15 ticks the magnitudes of generated state values fit in 102 bits and transformation coefficients in 101 bits. Positions stay unwrapped. The renderer handles tile boundaries and interpolation. Long accelerations test arithmetic limits beyond ordinary scene durations.
