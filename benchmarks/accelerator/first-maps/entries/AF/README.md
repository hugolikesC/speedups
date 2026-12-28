# Library filing keys for periodical issues

A catalogue import mixes uppercase and mixed-case titles, extra spaces, Roman volume numbers and unpadded issue numbers. The filing key folds the title to lowercase, collapses spaces and drops an initial word “the”. It keeps “Theatre” intact. Two decimal digits each for volume and issue put issue 9 before issue 10 when the library sorts the keys as text.

For example, `The Cobalt Hill Book Journal, Vol. XLIX, No. 9` becomes `cobalt hill book journal / 49.09`. The result is a tuple of keys in input order. Sorting the catalogue is a separate step.

## Input assumptions

Each printable ASCII label uses the exact separators `, Vol. ` and `, No. `. Volumes use canonical Roman numerals from I through XCIX. Issues run from 1 through 12. The generator rotates through 64 fictional publications. Each complete pass advances each publication by one issue in a cycle of 1188. Even at 8192 inputs each title appears only 128 times, so no issue repeats for that title.

## Batch work

The single-label operation reads Roman digits from right to left, subtracting a smaller digit before a larger one. The batch operation separates the two decimal places. In this range only X, L and C occur in the tens prefix. Every nonempty ones part starts with I or V, including IX. The two digit alphabets therefore determine the split and the decimal digits exactly.

Within one call, distinct labels can share a title or a volume and issue. The batch function normalizes each distinct title and decodes each distinct edition once. An insertion-ordered dictionary preserves the original order for unique inputs. Repeated labels use a final lookup at every position.

Building the dictionaries and splitting labels costs work even when few components repeat. Tiny batches and unrelated publications with different editions can favor a direct map. All temporary tables belong to one call.
