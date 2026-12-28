# Ordered map for uneven bursts

Short batches use a direct map. For longer batches, reuse requires every input to have the same exact built-in type, either int, str or bytes. The check compares types by identity before any value comparison or hashing. A mismatch sends the entire batch through the direct path in order, including any repetitive prefix.

A constant batch needs a single callback and tuple repetition. Otherwise, each block of up to 1,024 positions gets a fresh decision. A constant block repeats one cached result. For mixed runs, a single itemgetter can retrieve all positions from the cache, including duplicates at arbitrary distances. On a miss, a dictionary in first-occurrence order identifies which values need evaluation. The original block supplies the lookup keys in output order. This avoids tracking run boundaries or assuming equal run lengths.

Large blocks sample adjacent pairs spaced 17 positions apart. An entirely distinct sample favors direct mapping. A block with more than three quarters distinct keys also goes direct once the keys have been counted. Both decisions clear the cache. These heuristics can miss periodic repeats or small bursts. Later blocks can still use reuse even after a long stretch of unique values.

Reuse assumes a pure deterministic function with immutable results. Dictionary membership distinguishes missing keys from results such as None and False. Only the lookup catches a missing key. Callback errors propagate, with StopIteration converted to RuntimeError. Direct mapping detects that exception by checking for a shortened result.

The cache is local to the call. Clearing it above 3,072 entries before admitting another block bounds the union of cached and incoming keys at 4,096. Block slices and lookup tables are bounded. Large mixed batches use an output list and a final tuple, both linear in batch length. Repeated expensive calls are the main opportunity. Cheap callbacks, hash collisions, changing data and the full type check can outweigh any savings.
