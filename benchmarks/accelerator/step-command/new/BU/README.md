# Material use on a drawer slide assembly line

Each kit contains two rails. A short kit takes six screws and a long kit takes eight. A production run fixes the two rail lengths and repeats a sequence of three to seven mixed trays.

The first two fields count short and long kits at assembly. The third counts kits waiting for packing. The remaining fields record millimetres of rail consumed, screws used and kits packed.

At each tick, packing finishes the waiting tray. Assembly charges materials for its current tray and passes it to packing. A new order enters assembly. The opening ledger already includes materials for the waiting tray.

After two advances, incoming orders determine both stations. Material and output totals grow linearly, with at most 22,800 millimetres consumed per advance. Initial station quantities affect those totals only once. The model assumes full trays move on schedule without scrap, shortages or rework.
