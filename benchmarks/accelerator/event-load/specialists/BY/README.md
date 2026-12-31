# Counting orchard flow durations on a resampled clock

The controller rounds each second of a 43,200-second night up to a sample boundary. On a horizon of H ticks, successive seconds map at least `H // 43200` ticks apart. When this gap reaches two, choose the largest power of two within it. Slots of that width preserve order and separate distinct boundaries. Storing the original ticks preserves uneven gaps. At most 86,400 slots suffice.

Each array uses at most four entries per record plus one. Short grids use single-tick differences. Sparse logs and unexpected slot collisions use a dictionary and sort the changed times. Deferring a pulse’s end lets a matching negative tail move that end to the early closure.

Each gap belongs to the flow after all changes at its left endpoint. Dictionary operations take expected constant time. Sorting boundaries and observed flows can cost O(n log n) for n records.
