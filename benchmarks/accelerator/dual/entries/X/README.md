# Reusing the first answer for an intermediate value

A material schedule lists part codes such as `matte/001`, `gloss/002` and `matte/003`. The first stage extracts the surface finish. The second formats its display name. Different part codes can share the same display name. The three labels in order are MATTE, GLOSS and MATTE.

## When to keep a dictionary

Short jobs of fewer than 16 items use two lazy maps. On larger jobs a dictionary records each eligible intermediate's first position in the answer list. The eligible types are exact int, str and bytes. A second type gets its own dictionary only if it appears. All other types go directly to the second stage. Each position finishes before preparation advances.

A prefix of roughly twice the square root of the job length, rounded using its bit length and capped at 4,096, tests for a repeat while producing actual answers. Each first insertion also checks for an earlier position. With no hit in the prefix, two lazy maps process the remainder. This limits dictionary work on distinct streams. It can miss a repeated region that begins late.

The first repeat selects the type to keep. Other dictionaries are released. A type check and one lookup find the saved position on subsequent hits. Fetching by index works for any answer, including None, False and unhashable objects. A new key arriving at capacity clears the dictionary before insertion. Storage is bounded by 4,096 intermediate keys plus the answer list and returned tuple. A working set just above capacity can cause frequent recomputation.

## Correctness and costs

Exact type checks keep booleans, subclasses and unrelated types out of the dictionary. They also keep text and bytes separate. Ordinary dictionary equality resolves hash collisions. The code never catches KeyError. An explicit StopIteration from the second stage becomes RuntimeError. When a callback inside map signals early exhaustion, the short output length detects it before any result is returned.

This approach always pays for preparation. It can save work when many distinct records share an expensive second step. Cheap finishing, repetitions of a different type or a single early hit followed by distinct values can leave the checks and storage costing more than the work saved.
