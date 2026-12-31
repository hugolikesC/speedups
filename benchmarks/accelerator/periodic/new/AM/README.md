# Carrier movements on a battery inspection line

A production planner tracks reusable cell carriers through six buffers. In order these hold loaded carriers, two parallel inspection queues, a scan queue, carriers ready for unloading and returning empty carriers. Two cumulative counters record individual carrier transfers and cells released.

Each tick advances one inspection lane while the other waits. The selected lane receives the loaded queue and sends its previous contents to scanning. Scanned carriers advance to unloading. Unloading releases a fixed number of cells per carrier and sends empty carriers back for loading. All transfers use the old buffer counts. The lanes alternate.

Each stroke permutes the six inventories, preserving the fleet size. Every carrier can contribute at most one move and one load of cells per tick. Consequently the counters and coefficients of composed updates grow at most linearly. The model assumes immediate reloading, enough buffer space and no rejected cells.
