# Finding repeated work after a quiet start

A label printer receives distinct entries such as `17/paper` and `28/paper` in the first rows of a large job. Preparation removes the entry number. The second entry can reuse the label for paper. A repeated entire entry can skip both stages.

The map observes up to 16 real positions at a time. Each position contributes its answer immediately. With no hits it runs the two callbacks directly through nested maps for 64 positions, doubling the gap up to 384 while hits remain absent. One hit enables up to 48 more positions of reuse. Several hits enable up to 240. A stage checks only the last exact type that hit there. Jobs shorter than 32 go directly through both callbacks.

For jobs of at least 256 positions, a continuation starting before the last 48 positions cannot cross into them. This places a full observation inside the final 64 positions even after a long distinct prefix. A shorter burst can still fall between observations. A change of type or a few accidental repeats can also lead to unproductive lookups.

## Exactness and storage

Each stage keeps separate dictionaries for plain integers, strings and bytes. Other values bypass lookup at that stage. Each key records the output position of its first observed occurrence since the last reset. Only a strictly earlier position can supply an answer. This permits any immutable result, including False and None, without testing the result itself. Ordinary dictionary equality resolves hash collisions.

A miss completes before the next preparation begins. Callback errors propagate. A short direct map or an explicit StopIteration raises RuntimeError. Each stage clears its tables when fewer than 256 entries remain available under its 4096-key cap. No window can store more than 256 keys per stage. All tables belong to one call.

The output takes linear space. Bookkeeping also takes linear expected work with ordinary hashing and bounded key costs. Cheap callbacks and mostly distinct values can favor a direct map.
