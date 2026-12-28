# Reuse filtered byte streams across related outputs

Each job produces an ordered tuple of byte strings from one immutable byte stream. Each output independently drops some input codes and translates the others one byte at a time. Order and duplicates matter. The input contains data and application settings. Every call discovers the selectors, builds its tables and materializes all outputs locally.

## Jobs

- Sensor histories report the excess of each sample meeting a threshold, in threshold order. Thresholds range from 0 through 256.
- Indexed graphics export each layer's local palette indices, followed by red, green and blue streams for each material within that layer.
- Print jobs export the program numbers for each line, followed by commands for its optional finishing stations. A command of 255 skips the station. Two order codes may use the same program.
- The adverse catalog uses very few program numbers. Orders that look identical to the printer often require different finishing.

Graphics and print catalogs provide 256 entries per attribute, indexed by the input byte. Layer, material and line identifiers start at zero. Empty groups produce empty streams.

## Methods

`direct` calls `bytes.translate` once per output. `strong` first removes codes unused by every output and shares filtering across fields with identical selectors. This is especially useful for RGB triples.

`optimized` processes groups of equal selectors in descending domain size. A completed output can supply a narrower group when its domain strictly contains the new domain and its emitted bytes determine all the new decisions. Of the valid parents examined, use the shortest actual stream, starting with the original input. Only the order of computation changes. Output slots keep their original order. Jobs of at most 1,024 source bytes or fewer than three groups use the shared method directly.

To verify a parent, map the child codes to their parent bytes. Deleting those bytes from the parent's one-byte-per-code table must remove exactly as many positions as the child has codes. Any extra removal would conflate an excluded code with an included one. Where two included codes share a parent byte, translate those bytes back through each proposed child table and require exact equality with the requested values. Thus both deletion and every emitted value are well defined. By induction, a chain of accepted translations preserves the complete ordered result.

The additional `nested_raw` control chooses a smallest enclosing selector by domain size and keeps its filtered original codes for descendants. This separates savings from narrowing the input from savings due to using a required output as the index. Raw codes can be preferable when output mappings discard information.

## Cost and limits

For F fields, G selector groups and N source bytes, direct scans FN data bytes. Reuse scans at most GN data bytes plus the sizes of any temporary filtered streams read by multiple fields, counted once per field. Planning can require O(256 F²) work for subset and mapping checks, plus group sorting and application-specific field construction. Tables and domains use O(256 F) space. The required outputs double as parent streams. An exact-selector group can also need one temporary stream of up to N bytes. No state survives a call.

Narrowing helps when many fields can consume much smaller streams. Overlapping domains without containment, dense outputs and conflicting aliases can leave only extra planning work. The method assumes independent byte decisions. It cannot directly express position-dependent filters or variable-length replacements.

## Replay

Run `python3 -B check.py` in this directory with Python 3.10 or newer. The checks compare all four methods to independent scalar implementations and enumerate 1,296 parent and child mappings. Reported reads sum logical source lengths for stream translations, including intermediate streams. Lookup-table processing, allocation and physical memory traffic are separate from these counts.

```python
from trial import optimized

job = (bytes((3, 5, 8, 5, 2)), ("alarms", (5, 3, 7)))
assert optimized(job) == (bytes((0, 3, 0)), bytes((0, 2, 5, 2)), bytes((1,)))
```
