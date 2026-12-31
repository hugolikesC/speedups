# Pricing panel deliveries from three counts

The invoice is in cents. For n panels the dispatch fee applies n times. Distances start at one bay, so the haul charge uses n(n + 1)/2 bay lengths.

Completing the square in the crane condition gives (x − station)² ≤ station² − c, where c is the constant coefficient. The integer square root gives the largest eligible displacement, including equality. Count the station once and clip the number of reachable bays on each side to the available space. The marshal charge starts at the crossing index. Both adjustments apply wherever they overlap.

The shortcut uses a fixed number of integer operations. It assumes an integral station inside a nonempty plan, sufficient reach for the setback and a crossing between zero and n. Empty plans cost zero.

Independent checks locate changes by binary search and pair the first and last quotes in each interval.
