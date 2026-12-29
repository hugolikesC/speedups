# Separate reuse decisions for a two-stage map

A workshop receives orders such as `oak/9`, `pine/4` and `elm/9`. The first function reads the part count. The second computes the number of four-part trays required for that order. The results are 3, 1 and 3. The first and last records differ but share a tray calculation. Repeating the whole order can also save the parsing step.

## Choosing what to keep

Matching endpoints trigger a check for a single repeated input. Every element must have the same eligible type and value before one answer can fill the whole tuple. Otherwise the algorithm works in pages of at most 4096 positions.

For a page with at least 16 positions, the algorithm checks a short prefix and evenly spaced positions for duplicate inputs. The stride is the integer square root of the page length. Evidence of repetition prompts a full type check. An insertion-ordered dictionary groups a homogeneous page if at least one eighth of the positions repeat. It preserves the order of first occurrences. The original sequence then selects the corresponding answers, including duplicates.

With at least 16 requests left after grouping, the algorithm resolves a prefix of about the square root of the request count. Each preparation is followed immediately by its answer. Only the first intermediate type is considered for reuse. Without a repeat, nested maps handle the rest. With one recurring key, an equality check avoids hashing fresh copies until the key changes. A dictionary maps intermediate keys to positions in the output list. Its indices allow any answer, including false values or unhashable objects.

## Limits and safeguards

Only exact integers, text strings and byte strings enter a lookup. Type checks prevent comparisons between text and bytes and exclude booleans and subclasses. Other intermediate types go directly to the second function. Callback errors propagate. A direct StopIteration or an unexpectedly short map becomes RuntimeError before processing another page.

The two dictionaries each hold at most one page of keys. A page can miss repeats outside the sample or across its boundary. An early cluster followed by distinct keys can pay for a table that saves little. Short jobs, cheap functions, expensive hashes and many collisions can favor direct evaluation.
