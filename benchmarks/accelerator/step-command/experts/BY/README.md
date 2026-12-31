# Closing a three-shift carton ledger

A morning delivery exactly replaces the three stacks issued each day. The rack therefore returns to its opening level every night. The night crew sets the ledger to that level plus the next morning's stack. The dock then holds only good cartons packed during the afternoon and night.

The first afternoon truck collects the opening dock inventory plus good cartons from the opening stack. Later trucks collect a full day's issues less damage. The first night posts any initial discrepancy between the ledger and physical stock. Every completed day also posts that day's damage. Multiplying these daily changes by their respective counts leaves at most two literal shifts.

This shortcut assumes the generator's fixed rows and shift order. Each regular load is at most 5,670 cartons and daily damage at most 24. Through 10¹⁵ shifts, shipments stay below 1.9 × 10¹⁸ and losses below 8.1 × 10¹⁵. All calculations fit signed 64-bit integers. Returning six independent big integers takes constant work and space.
