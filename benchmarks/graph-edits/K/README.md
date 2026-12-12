# Build and test artifact signatures

`workload.cases(seed)` creates two fixed dependency graphs with separate streams of edits. Every stream begins with a full build. Apply all replacements in each subsequent frame together and return the complete ordered tuple of requested signatures.

| Case | Inputs | Computation nodes | Targets | Frames | Full node evaluations |
|---|---:|---:|---:|---:|---:|
| `package-links` | 120 | 320 | 48 | 84 | 26,880 |
| `report-resources` | 80 | 782 | 42 | 61 | 47,702 |

A file signature is the SHA-256 digest of its bytes. Each composite signature hashes a one-byte tag followed by the ordered, fixed-width child digests. The signatures themselves are the requested values.

## Package links

Eight support libraries feed 24 converters. Each converter uses a shared record definition and one specialist library. Eight applications each link three converters. Every package supplies a text schema, a binary lookup table and a test fixture.

A generator discards comment lines, sorts independent declarations and emits an ASCII descriptor. Its signature and the imported interface signatures determine the public interface (`I`). The interface and table determine the object (`O`). The object and imported links determine the linked artifact (`L`). That link and the fixture determine the test bundle (`T`). The targets are the eight application links followed by all 40 test bundles.

The first edits reformat the common schema, widen a field and undo the widening. Reformatting changes the input but leaves the descriptor byte-for-byte identical. The field change reaches every application. Later edits replace one or two inputs at a time, including fixture-only updates that affect just one test bundle.

## Report resources

A monthly report viewer has five metrics, four regions and four languages. Each source row holds a heading, a button label, help text and a source reference. Blank translations inherit the corresponding English field. Missing translations are selected once for each stream.

A resource file stores three UTF-8 fields separated by zero bytes. A visual test fixture shows the heading and a bracketed button label on separate lines. For each language and metric, four regional files form a pack (`R`) and four fixtures form a preview set (`V`). The targets are the release and test roots (`B`, `G`), then the 20 packs and 20 preview sets in language and metric order.

Ten monthly updates each refresh all 80 source references, then replace English help, English headings and three translated catalogs in separate batches of 20. Reference changes leave all generated files unchanged. Help edits change resource packs while preserving every preview. An English edit propagates to a translated field only when its override is missing.

## Verification and scope

Use Python 3.10 or later with the standard library.

```sh
python3 -B -bb check.py
```

The checks replay seeds 1 and 2, compare every target with independent build recipes, verify graph bounds and reachability, and repeat callbacks out of order with equal inputs. Both graphs use invented data. They model artifact dependencies and staging edits. They omit disk access, compilation, execution of tests, and discovery of edits or dependencies.
