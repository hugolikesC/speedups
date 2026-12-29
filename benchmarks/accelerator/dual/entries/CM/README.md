# Reuse results inside an ordered two-stage map

Imagine a stockroom with twelve numbered slots per bin and four bins per bay. A slot number divided by twelve with the remainder discarded gives the bin index. The next step formats that bin's location. Slots 12 and 13 are different inputs, yet both produce bin 1 and the label "Bay 1, shelf 2". A batch of distinct slot numbers can share much of the formatting work.

## Two decisions

Each block contains at most 4,096 inputs. Small batches use two nested maps. For a larger block, a repeated primitive in a short uniform prefix suggests that indexing raw inputs may help. Only if every input in the block has the same eligible type does the code use an insertion-ordered dictionary to keep the first occurrence of each key. After processing the keys it gathers every answer in the original order.

The next decision uses the prepared values observed during normal evaluation. Three dictionaries keep exact integers, strings and bytes separate. A lookup returns the position of the first answer, so even an opaque result, False or None needs no special treatment. Every other type passes to the callback directly. Subclasses and custom metaclasses are handled using type identity alone.

The initial window covers roughly the square root of the positions, enough to give many possible pairs without indexing the entire block. A hit keeps the tables active. With no hit the code runs a stretch of nested maps and checks another window about a third of the way through the block. If neither window sees reuse, nested maps finish the rest. The checks require no extra callback calls.

## Order and limits

Each preparation feeds its finish or a known answer before the next preparation starts. A callback KeyError propagates. A built-in map can interpret StopIteration as exhaustion, so the implementation checks the number of answers before resuming after a direct stretch and at the end of the block. Early termination becomes RuntimeError.

Tables are local to a block. Each stage retains at most 4,096 keys in addition to the ordered output. Expensive repeated finishes can justify the indexing work. Cheap callbacks can favor direct mapping. The windows can miss late repeats, one early hit can keep a mostly unused table active, and keys crossing a block boundary may need a fresh calculation.
