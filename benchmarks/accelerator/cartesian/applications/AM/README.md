# Storage for uncompressed cinema takes

A crew estimates archive bytes across capture choices. For every twelve planned takes the model samples four camera profiles, two sound setups and one archive policy, rounding each count up. Short action shots tend to use more cameras. Profiles pair width with height and cap 6,144-pixel-wide frames at 30 per second.

Recording includes lead and tail seconds. Each camera stores a clip header plus frames containing pixel bytes and a frame header. One shared sound file stores a header and samples across all channels. Each copy includes all files and a manifest.

The sum covers every combination, including repeated profiles. Divide by the number of profile, sound and policy combinations for the average shoot budget. Compression, fractional rates and filesystem padding are excluded.
