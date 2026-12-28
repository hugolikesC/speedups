# Defer indexing distinct results until a later block needs them

An empty job returns immediately. Singletons and pairs call the function directly, with one call for a pair of equal eligible values. Larger jobs check every input type before comparing any keys. Only exact strings, integers or bytes of a single type qualify for sharing. All other jobs run the callback in position order without hashing or comparing the inputs.

A constant eligible batch needs one evaluation. For up to 4096 positions, an insertion-ordered dictionary identifies first occurrences. Distinct inputs take the ordinary map path. Otherwise the mapper fills the dictionary once per key and looks up the answers in the original order. This suppresses even a single duplicate in a short transaction, which can matter for expensive functions.

## Longer jobs

The mapper processes 2048 positions at a time. When a block has all distinct keys and no overlap with the previous table, it appends the mapped results directly. It keeps the ordered keys without assigning each result to its key. If the next block shares any of these keys, the corresponding output slice supplies the values in exactly that order.

When a table has values, a block first tries plain lookups. A miss discards only the newly appended cache hits. No callback has run for that block yet. The new dictionary then takes available answers from the previous one and evaluates missing keys in first occurrence order. A complete hit can keep the same table for the next block.

Values such as False and None remain ordinary answers. Dictionary membership and a separate flag determine availability. Direct calls translate StopIteration to RuntimeError. A built-in map can consume that exception as exhaustion, so every callback map also checks its output length.

## Costs and limits

At most two 2048-key dictionaries or one 4096-key dictionary are live. The result takes linear space, including a temporary output list on long jobs, plus bounded block scratch space. With ordinary hashing, bookkeeping takes expected linear work. Hash collisions and wide keys can make it more expensive.

Checking types and building dictionaries can cost more than a cheap callback on unique inputs. A late miss can waste most of a block of lookups. Keys that leave the retained table may need evaluation again, especially when large working sets alternate. Each job starts empty.
