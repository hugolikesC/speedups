# Selecting a reusable interval engine

The [fixed tournament](PLAN.md) ranks up to 99 implementations on nine development streams. A single choice then faces the 66 earlier comparison streams and twelve new ones. The first three domains use the original online adapters unchanged. The last two test order sensitivity and incremental reuse with different reductions.

## Reproduction

Use a trusted checkout. Python 3.10+ is sufficient for the small synthetic tests. Real measurements require GIL CPython 3.13 and 3.15, the existing verified parent interval study and its three bulk family studies. No network or external packages are needed. Run from this directory. The tests use temporary mock candidates, small independent fixtures and fabricated timestamps.

~~~sh
python3 -I -B -S -bb check.py
export PYTHONHASHSEED=280173
python3.13 -B -S trial.py --freeze
python3.13 -B -S trial.py --check development
python3.13 -B -S trial.py --measure development --out development-313.json
python3.13 -B -S trial.py --choose development-313.json --out choice.json
~~~

Publish the choice before opening the transfer phase.

~~~sh
python3.13 -B -S trial.py --check test
python3.13 -B -S trial.py --measure test --out test-313.json
python3.15 -B -S trial.py --measure test --out test-315.json
python3.13 -B -S trial.py --verify development-313.json test-313.json test-315.json
python3.13 -B -S trial.py --replay development-313.json test-313.json
python3.15 -B -S trial.py --replay test-315.json
python3.13 -B -S tables.py > RESULTS.md
~~~

For published records, go directly to verification and replay. For a new run use a separate clean copy without generated JSON in this directory. The original family records in the parent tree must stay in place. Each submission lives at CODE/candidate.py. Append --held-directory DIR to trial.py and tables.py for a separate root containing those code folders. The same roster and byte contents must remain available throughout.

Freeze only hashes sources. It writes sources.json, including a digest of the plan, upstream programs and every available candidate. Optional --failures FILE maps codes to printable public rejection reasons. Checking development executes candidate code, records its first failing phase if any and fixes eligibility.json. Every admitted candidate is measured. The selection step repeats the preflight and records the exact rank products, selected source digest and development record identity. No candidate or transfer method may be substituted after opening the panel. A checksum binds content and detects accidental changes. It cannot authenticate an author, publication order or a clock observation.

## New interval laws

**Ledger.** For a block store the net cash flow d, the minimum prefix m including the empty prefix and the first absolute position attaining a strictly negative minimum. In a left-then-right concatenation the two candidates for the new minimum are m₁ and d₁ + m₂. Keep the left position on ties. Net flow adds. The empty identity is (0, 0, None). This follows directly from splitting the prefix set and is associative. Reversing the order can change the reserve. The adapter boxes both items and contributions so a correct generic engine needs no comparison or hash operation on them.

**Affine.** Each item maps an incoming state to a successor and a transform x ↦ ax + b + i modulo 1,000,003 at absolute offset i. A repetition keeps the offset fixed. For transformations (a, b) followed by (c, d) after offset adjustment, the ordered result is (ca, cb + d) modulo the same integer. Identity is (1, 0). State flow selects the right action. Left-to-right composition is associative, and arbitrary reversal gives a different answer. The reference accumulates one action from the original register, while the adapters apply each returned action to the current register.

## Scope

Candidates may assume valid operations while Generic also checks its inputs. The comparison therefore includes potential validation savings. The timer ends after deleting the engine reference. Cyclic garbage can survive that point and be collected later. The tests cannot establish purity, bounded memory usage or correctness on every legal call. Inspect candidate sources and failed cases separately before reuse. The specialist controls for the two new families are predeclared alternatives. A different data layout or application-specific index can still win.
