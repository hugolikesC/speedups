# Summing crane usage by crossing

An eight-move shuttle trip carries a pallet out and returns the empty lifting frame. Each crossing climbs, moves the bridge and trolley, then descends. Positions use centimetres. The other fields record suspended kilograms, three axis totals in kilogram-centimetres and delivered kilograms.

Every complete crossing covers the same absolute distance on each axis. Count one delivery per full trip and another if the remainder reaches move four. The first delivery uses the incoming mass, even if negative. Later deliveries use the scheduled loaded mass. Subtract one frame mass per delivery for the payload total. Add one frame mass per completed return to the outbound mass sum for the usage calculation.

Complete trips restore all coordinates. A partial crossing climbs from its own end, then charges the bridge after two moves and the trolley after three. Release and pickup replace the mass only after charging the descent.

The calculation uses a fixed number of integer operations and temporary values. Larger totals need wider integers. The shortcut requires the paired distances and fixed mass resets of this route.
