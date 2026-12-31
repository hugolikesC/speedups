# Predicting horizontal motion in an animation preview

An editor stores animation clips in blocks of eight pose samples. Each state identifies a block and playback direction. Its cost is the signed horizontal displacement of the animated object over that block, in sixteenths of a pixel. Each preview starts with zero displacement and reports the next state and total offset after a requested number of blocks.

A repeating stride can keep moving the object across the scene. Two different entrances can accelerate into the same stride. Other clips play forward and backward, with reversed blocks undoing the original motion. An odd block count permits a pause at the turning point. A single move can also finish on a stationary pose.

Previews start at cue points or arbitrary positions. The model assumes fixed transitions, integral displacements and no blending or interruptions during playback.
