# Why reuse preserves the verdict

Fix the schema snapshot, the byte limit and the supported JSON profile in the [README](README.md). The reference decision decodes exactly one UTF-8 JSON value, checks the profile, then checks that value against the schema at depth zero. The code is ordinary Python. The argument below explains the invariants behind the shortcuts, and [check.py](check.py) tests them against an independent whole-document interpreter.

## Compiled checks

[schema.py](schema.py) copies and checks every schema node before processing any data. JSON numbers are represented as Python integers or exact finite decimals. An integral decimal has no nonzero fractional digit. This is checked directly on its coefficient and exponent, independently of the caller's decimal precision. Booleans have a separate type. In particular, a numeric enum cannot admit a boolean just because Python compares `True` equal to `1`.

The decoder checks duplicate keys before discarding member pairs. Known keys are valid Unicode because they compare equal to already checked schema keys. Additional keys and unconstrained string values are checked for surrogate code points too. In an object with all fields required and additional properties prohibited, matching the number of members and finding every required name proves exact membership. A missing field supplies a sentinel which none of the typed child checks accepts. In all other objects, required membership and the check of each present field enforce the two directions separately.

The profile counts enclosing containers. A container at depth 63 is the 64th one and is allowed. Its children are checked at depth 64, where only scalar values may be admitted. Extra properties and arrays without an items schema still obey the same profile.

## Whole records

The verdict cache in [engine.py](engine.py) belongs to exactly one schema snapshot. Its keys are immutable `bytes` objects. The most recently used key can match by full bytes equality without hashing. Other dictionary hits also require equality, including in case of a hash collision. Negative verdicts and positive verdicts follow the same rules. The cached result is a boolean, so clients cannot mutate a cached parse tree. One lock serializes updates and lookup for a shared validator.

## Interpreter stack headroom

A Python recursion failure depends on the caller and cannot justify a cached negative result. If the standard decoder or the recursive schema walk runs out of interpreter stack, the validator retries the complete strictly decoded text with a fresh explicit stack. It starts at the beginning with no inspection horizon. Each closed container has passed the same member, length, depth and type checks. A final number receives a whitespace delimiter to commit its syntax, numeric bounds and allowed values. Whitespace cannot supply a missing digit or finish an incomplete object, string, literal or escape. Acceptance requires a completed root, no pending token, no open containers and no trailing data besides permitted whitespace.

An interrupted layout probe cannot establish validity. The reference is dropped and the document is checked in full. An interruption during optional learning leaves the already established full verdict intact. If even the explicit-stack retry exhausts Python resources, the exception escapes before a verdict is inserted into the cache. [Regression tests](test_stack.py) cover these paths.

## Complete child values

The layout learner starts with a fully validated reference. It identifies disjoint complete child values, recording their precise source spellings, child schemas and original depths. Object keys never become replacement slots. A container is either a single slot or is visited for its children. Source offsets count characters of the strictly decoded JSON text, including escapes, before JSON string unescaping. The boundary reader uses the standard scanner only for decoded key names and token ends on this validated text. Its temporary numeric values have no role in any verdict. For a broad container, the recursive visitor returns the position immediately after the matching closing delimiter. Its parent therefore receives the complete child interval even when that child was partitioned further.

Write the accepted seed as

~~~text
L0 V1 L1 V2 L2 ... Vm Lm
~~~

Every V is one complete JSON value. Every following L begins with optional JSON whitespace followed by a comma or a closing bracket or brace. Even the last slot lies inside a container, so the last L includes a closing delimiter. This **separator condition** matters because a decoder started at an arbitrary offset can consume only a proper prefix of a number.

A successful probe consumes each literal exactly. For a V it either matches the old spelling exactly or decodes one new value and checks it at its original schema and depth. The entire tail and the final input length must match. Thus a partial number cannot be accepted accidentally. For instance, if the cached spelling is `1` and the candidate starts with `10`, matching only the `1` would leave a digit where a delimiter must be. The explicit check for digits and exponent characters lets the probe decode the new number sooner.

Exact literals fix the parent keys, punctuation and element counts. Each replacement is one well-formed value with a valid subtree. The supported schema has no predicates comparing distinct child values. Induction from the changed children to the root therefore preserves validity. Coalescing adjacent stable slots into longer literals and comparing whole consecutive groups both preserve the same partition. Sampling a few spans to decide whether to build a plan never authorizes acceptance.

**A failed probe says nothing about validity.** For example, replacing the `1` of `{"x":1}` with `1,"y":2` produces a valid object under an open schema. That edit fails the old separator test. The full parser gets the final decision. The same retry applies to structural changes, whitespace variations, a thirteenth changed slot and failed child checks.

## Sliding arrays

[window.py](window.py) maintains one previously checked root array. It records the start of every element and the end of the final element. For each index i, the character position in the current text is `starts[i] - base`. Initially the base is zero. For a proposed shift k, the candidate must have a valid opening bracket, followed by optional JSON whitespace and the exact entire old interval from element k through the end of the final element. This interval contains exactly N−k old elements with their separators. A short probe can rule out a shift but cannot establish it.

The verifier then requires k comma-prefixed values, decoding each under the original items schema at depth one. A closing bracket and only allowed whitespace must follow. A number accidentally truncated at the reused boundary fails the comma test. The result is again an array with N checked elements. Any permitted ambiguity between shifts is harmless because each successful partition independently proves the whole array valid.

If the copied interval begins at position p in the new string, the updated base is `starts[k] - p`. Subtracting it translates every retained start by the same displacement. New logical offsets are the actual starts plus the new base. The update commits only after the complete parse succeeds. A failed attempt cannot corrupt the reference. This invariant is independent of the origin of other recent whole-record cache hits.

## Incremental rejection

[prefix.py](prefix.py) tracks open containers, decoded keys, the next grammatical position and any unfinished token. The guard can reject only when appending bytes cannot undo a failure. Examples include an invalid UTF-8 sequence, an unexpected delimiter, a repeated decoded key, an impossible type, an exhausted array limit or an invalid escape. A length maximum can reject while a string is still growing. A minimum or a required field is tested when its string or container closes. String choices are reduced only by already decoded characters. An escape for a high surrogate requires a following low surrogate escape.

A number can change meaning when another digit, decimal point or exponent arrives. A delimiter must commit it before a value bound can reject it. The byte count and absolute explicit exponent are monotone while their digits arrive, so their profile caps can reject earlier. Grouped integer runs are limited to comma-terminated whole tokens in arrays with no per-item predicates beyond the numeric type. Array capacity is still checked. An unfinished token at a chunk boundary or at the inspection horizon is never treated as committed by that boundary.

A successful feed means only that no definitive error was observed. `finish()` checks the entire retained byte string through the ordinary validator, including any bytes beyond an optional horizon. A failed feed is permanent. The byte limit applies to the complete stream regardless of the horizon.
