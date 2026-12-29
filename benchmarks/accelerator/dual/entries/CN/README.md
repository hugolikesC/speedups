# Reusing finished values by output position

A tile order identifies a color and a quantity. Preparation extracts the quantity. The next step rounds up to cartons of twelve. Both "ochre 25" and "slate 25" need three cartons. The records differ, yet the second order can use the first order's carton count.

The implementation prepares each input once, in order. It keeps a dictionary for each eligible intermediate type. One call to setdefault finds the first stored output position or records the current position. Every earlier position already holds a finished answer, so a smaller index allows immediate reuse. A new position calls the second function before preparation advances. An answer can be false, absent or unhashable because the tables hold indices only.

Only exact integers, strings and bytes enter the tables. Separate tables keep text and bytes apart even on a hash collision. Other values go straight to the second function. No input or final answer needs a hash or equality check. The three dictionaries hold at most 4096 keys combined and clear together when full. Clearing in place keeps the bound lookup method valid. The result list and final tuple use linear space. The tables and iterator belong to one call.

Jobs shorter than 16 use nested map calls. After 32 consecutive misses, the same lazy iterator feeds a direct stretch of up to 128 items. Further runs of misses double this allowance up to 1024. A hit restores the initial allowance. This limits indexing on long stretches of new values and periodically checks for renewed reuse. A direct stretch can miss a sudden run of repeats. Cheap second stages, expensive first stages and frequent table resets can leave little benefit.

A callback that raises StopIteration may truncate a map. The implementation checks each direct stretch before consuming more input and checks the complete length before returning. Both early termination and explicit StopIteration become RuntimeError. Other callback failures propagate immediately.
