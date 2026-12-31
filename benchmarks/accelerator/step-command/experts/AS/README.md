# Advancing a tray roster

Inspection precedes assembly, and deliveries arrive at closing. A working station clears its opening trays. Zero labor rates mark isolated changeovers. The first working assembly day moves all opening kits into inspection. The next working inspection day clears every remaining opening tray. This takes at most four days in a repeating roster of five to nine days.

Both buffer counts and their aggregate ages now depend only on deliveries during those shifts. Repeating the same shifts one roster later restores all four fields. Releases, lead days and labor never affect tray movement. Advance runs one rotated roster, saves the state at the requested remainder and adds each roster gain multiplied by the number of complete rosters. Short requests run directly.

Work is linear in roster length with constant space. With at most 20 kits, 40 queued trays and six days of age at release, daily gains cannot exceed 240 tray-days or 1,080 labor minutes. Signed 64-bit arithmetic covers 10¹⁵ days. Capacity limits could invalidate the recurrence.
