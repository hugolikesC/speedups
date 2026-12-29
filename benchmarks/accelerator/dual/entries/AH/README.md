# Choosing where to reuse a two-stage calculation

Consider print tickets such as `A/7` and `C/7`. The first step reads the page count. The second estimates the number of sheets for duplex printing. Both tickets need four sheets. Remembering the answer for seven pages can help even if every ticket number is different. When entire tickets repeat, remembering the ticket's answer can skip both steps.

## How the choice is made

Jobs under 64 items use two nested maps. Longer jobs begin with a short window of real requests. The window grows with job size up to 32 items. It records final answers under both original and prepared keys, counting hits separately for each stage and exact key type. Every request in the window contributes its answer to the output. There is no trial execution to repeat.

A window without a hit leads to a stretch of direct mapping. These stretches grow from 384 positions to at most 2048. The next window can still recognize a key from an earlier window. Once a window finds repeats, the stage and type with the most hits get a dedicated lookup loop. A tie favors the original inputs. The other tables are cleared. One hit earns a shorter initial block than several hits. Blocks grow up to 512 positions while at least one in eight positions hits. Falling below this threshold reopens the choice of stage and type.

## Correctness and trade-offs

The six dictionaries separate original and prepared integers, strings and bytes. Type checks use identity of the exact built-in type. Subclasses, Booleans and opaque objects pass through the relevant stage without a key operation. A private missing marker lets every callback result, including `None` and `False`, be a valid hit. Ordinary dictionary equality handles hash collisions.

Each item finishes before the next preparation starts. Explicit callback stops become `RuntimeError`. When a map consumes a stop as exhaustion, a result count check detects the short output. The lookup code never catches callback key errors.

The tables together hold at most 4096 entries. The processor reserves room before each exploration window and clears a full active table before adding a new key. Slices are bounded and output storage is linear in the batch length. All saved work expires when the call returns.

Widely spaced repeat patterns can fall between windows. A coincidental hit can also trigger unnecessary indexing. The chosen loop can miss useful repeats of other types or at the other stage. For cheap callbacks even a correct hit can cost more than another calculation.
