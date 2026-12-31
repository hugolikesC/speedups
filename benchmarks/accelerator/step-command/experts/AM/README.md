# Packed mass after three-stroke feed cycles

Each stroke routes every gram to exactly one destination before adding fresh grain and premix. The packer takes the old common bin only on stroke three. The first discharge includes the opening grain hopper, pan, cup and common bin. The opening premix waits in the cup with the first premix delivery.

After a full cycle the premix hopper holds the second and third deliveries. The next discharge includes the opening premix instead of those two doses. Correcting for this difference once lets every cycle after the first contribute the same six delivery amounts. After two cycles all five live inventories repeat. At most two trailing strokes remain, and neither changes packed mass.

The shortcut requires this fixed gate pattern and repeating positive doses. Generated inventories and the corrected opening amount fit signed 64-bit arithmetic. The solver checks available headroom before multiplying and uses arbitrary precision when needed. It takes a constant number of arithmetic operations and retains no schedule.
