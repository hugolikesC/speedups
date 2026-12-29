# Drop each lookup table when it stops finding repeats

A layout preview rounds widths up to 16-pixel cells, then formats the allocated width. Requests for 15, 16 and 17 pixels produce `16 px`, `16 px` and `32 px`. In the check covering every width from 1 through 4096, all inputs are distinct. The formatter receives the 256 cell counts once each.

## How the decision works

The mapper handles up to 4096 positions at a time. Blocks shorter than 32 use nested map calls directly. Larger blocks begin by computing real answers in order for a prefix near twice the square root of the block length. The two dictionaries record the first output position for an input or an intermediate value. An input hit skips both functions. An intermediate hit skips only the formatter.

At each checkpoint, a table that saved no calls in the latest interval is cleared for the rest of the block. The next checkpoint is four times as far from the block start, capped at the block end. With only the intermediate table left, map supplies prepared values one at a time. With neither table left, nested maps finish the block directly. Each new block starts fresh.

## Correctness and costs

Each table admits just the first eligible exact type it sees in the prefix, one of int, str or bytes. Other values bypass that lookup. This keeps text and bytes separate and avoids hashing or comparing arbitrary objects. Dictionary equality handles collisions. Positions refer to the shared output list, so even an unhashable result, None or False can be reused. Execution fills each position before starting the next one.

Explicit callback calls convert StopIteration to RuntimeError. A map can instead finish early, so each mapped segment has a length check before processing continues. Other callback errors propagate.

Each stage retains at most one block of keys. Temporary slices are also block-sized. A block of distinct inputs and intermediates drops both indexes after the prefix. Cheap functions can still make that setup costly. Repetition beginning after a table was dropped or involving a different type may go undetected. An isolated hit can also keep a table alive through a long stretch of new values.
