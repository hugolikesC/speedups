# Inspecting a waveform

A waveform editor requests the lowest level, highest level and sum of
signed samples in a selection. The sum supports a mean level display.

The generator blends each noise sample with the previous level. It draws
a gain every 48 to 384 samples, producing quiet stretches, silence and
bursts that can clip at the signed 32-bit limits.

Each cluster starts at a random position and moves a window by small
steps. Zoom widths range from 8 to 2048 samples, capped for short clips.
Some selections collapse or isolate one sample. After 12 to 28 selections
the editor requests the whole recording if space remains.

The model omits actual recordings and continuous zoom gestures.
