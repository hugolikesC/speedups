# Skipping laps on harbor boards

Each generated channel occupies consecutive tiles. Its last arrow points to its first tile on a circuit, or into an earlier channel on a canal. The generator caps each board at 91 tiles, including a possible short final extension.

For small batches the solver follows arrows until it crosses the same backward edge twice. The intervening steps form one full lap. Multiplication accounts for complete turns and a slice supplies the remainder.

For larger batches let P count coins strictly before each tile. Crossing a channel ending just before e and joining tile j shifts the target backward by e−j. Add P(e)−P(j) to preserve the total. Each channel inherits these corrections from its destination. Separate coordinates record when the circuit is reached and where its numbering starts. This handles entry partway around a lap.

A walk ending on a canal skips channels individually. The board size bound keeps total work linear in tiles plus requests. All storage is local to the call.
