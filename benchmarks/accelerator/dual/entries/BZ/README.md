# Choosing where to reuse a two-stage calculation

A paint catalog can have distinct samples such as `oat/19` and `oat/71`. The first function extracts the paint name. The second converts that name to a color. Indexing by name can share the color calculation. If whole sample codes recur, indexing by code can skip both functions.

Short jobs use nested maps. On larger jobs the first few real outputs populate two dictionaries, one keyed by input and the other by prepared value. If the first part shows no hits on a long job, the second observation window starts a quarter of the way through. The intervening items run directly in order. Every calculated output goes into the reply.

The dictionary with more hits keeps growing, up to 4096 entries. Input hits win ties. When the input table wins, new inputs can still use prepared answers from the sample if it showed intermediate reuse. With no hits, the rest of the batch runs directly.

Each dictionary accepts a single exact type drawn from int, str and bytes. Every access checks that type. Other values pass through the corresponding function without entering that dictionary. This keeps text separate from bytes and avoids comparing or hashing arbitrary objects. Results can be opaque, including False and None.

When hits dominate, one dictionary lookup supplies the answer. After 16 misses the loop tests membership first, avoiding exceptions for new keys. A run of 12 hits among eligible keys restores direct indexing. The try block covers only dictionary access and appending the result, so an application KeyError propagates. Each finish is resolved before requesting another input. A short map result signals a callback StopIteration and raises RuntimeError before any later work.

Sampling and type checks can outweigh cheap callbacks. A change in traffic can leave the wrong table active, and a full table keeps its earliest keys. Memory includes the output list and tuple plus at most 4096 entries per stage. All tables belong to one call.
