# Closing the postcard ledger from the last two orders

Each delivery moves sheets from the pending queue into stock. Each shift orders exactly as many sheets as it consumes. The sum of stock and both pending orders therefore stays fixed.

Zero shifts leave the ledger alone. After one shift the older pending order is the original second delivery. After two or more shifts both orders come from production. The newest equals 128 times the last shift’s lot count plus six. Subtract 128 times the signed growth increment from that order to find its predecessor. Subtracting both orders from the conserved sum recovers stock.

Lot counts form an arithmetic progression. Multiplying the number of shifts by the sum of the first and last counts and halving gives total lots exactly, even for negative growth. Each lot adds 500 cards and three wasted sheets. Each shift wastes six additional sheets.

The formula uses a fixed number of integer operations and temporaries. Integer sizes grow with the horizon. Different delivery delays or production limits would require a new derivation.
