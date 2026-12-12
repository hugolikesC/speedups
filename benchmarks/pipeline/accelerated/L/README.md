# Accessibility labels in a multilingual editor

A document editor exports the complete set of accessible control names after each interaction. Both scenarios return an array of control ID and text pairs. The IDs stay fixed while the spoken text changes. All inputs are synthetic.

## Two editing sessions

**Comment controls.** A reviewer starts with 40 open threads. Each has a jump button that quotes the selected text, a reply button and a resolve or reopen button. The reviewer moves focus, edits the quoted text, toggles a thread and sometimes types a reply without changing any button name. The interface switches from English to French to Japanese and back to English.

Of 119 transitions, 12 leave all labels unchanged, 72 change one label, 32 change two and three language switches replace all 120.

**Replacement preview.** A search panel has 32 slots. Each exposes the original line and its proposed replacement as separate labels. Twelve glossary edits each cover five pages of results. On the first page the user previews deletion before entering the replacement. Literal substitution preserves braces, backslashes, accents, tabs and newlines, with JSON escaping applied only at export.

On 59 of 71 transitions all 64 labels change. The other 12 refresh the 32 proposed labels. Both seeds produce over 4,200 distinct strings in 4,608 slots.

| Session | Frames | Labels | JSON bytes, seed 1 | JSON bytes, seed 2 |
| --- | ---: | ---: | ---: | ---: |
| Comment controls | 120 | 120 | 880,039 | 876,452 |
| Replacement preview | 72 | 64 | 427,796 | 427,888 |

## Writer contract

`stream.cases(seed)` returns a dictionary of `(names, frames, writer_factory)` triples. Call `writer_factory(names)` once and pass each complete value tuple to `encode(values)`. The schema requires distinct plain string IDs and one plain string value per ID in input order. Each string may contain up to 2,048 Unicode code points.

Both writers sort the raw IDs once and precompute escaped prefixes with the standard library’s `encode_basestring_ascii`. The example IDs already arrive in sorted order. A shuffled layout gets a fixed permutation. Each result is immutable ASCII bytes containing compact JSON and one LF.

- The comment writer compares groups of 16 values and quotes only changed fields. It rebuilds affected groups and joins their bytes. An equal frame reuses the previous complete reply. It retains one tuple, group snapshots, rendered rows, encoded blocks and the last reply. Storage scales with one report, independent of session length.
- The preview writer copies a template, fills alternate slots with freshly escaped values and joins once. This avoids tracking individual changes when most lines are new.

The writers specialize in string labels. They accept neither integer nor null fields. These examples exercise serialization and omit rendering, screen reader behaviour and user testing.

## Verification

Use Python 3.10 or later with its standard library.

```sh
python3 -B -bb check.py
```

The checks compare full bytes against `json.dumps` in both playback directions. They also cover group boundaries, restoration, equal fresh strings, controls, supplementary characters and lone surrogates. The last are artificial encoding tests only. Distinct raw strings can share a JSON escape sequence, so the comparison is byte for byte.
