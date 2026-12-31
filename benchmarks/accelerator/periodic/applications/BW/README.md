# Read demand on a rotating capture buffer

A recorder keeps five sealed captures. The first five state fields are their sizes in 4 KiB blocks, newest first. The last two count blocks read for replay and for archival copying.

Each tick seals one new capture. Before rotation, short replay jobs read the newest two buffers and full jobs read all five. The archiver reads the oldest once. That slot is then reused for the incoming capture. The direct loop updates both meters before shifting the five sizes.

The schedule repeats every four, six or eight ticks. Busy phases have larger captures and more short replays. Quieter phases allow an extra full pass.

Each buffer holds at most 32,768 blocks. At most 17 buffer reads per tick feed the replay meter. Each original size leaves within five ticks and neither meter feeds back, so composed coefficients stay bounded. Offsets grow at most linearly. Both meters fit in 69 bits through 10¹⁵ ticks. Logical reads ignore caching and bandwidth limits.
