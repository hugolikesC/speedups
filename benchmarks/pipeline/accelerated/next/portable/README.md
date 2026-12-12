# Boundary checks for the packaged row writer

This independent check uses `speedups.fastrows.build` in temporary storage
and `speedups.fastrows.load` on the resulting file. Run it here from a
checkout with GIL-enabled CPython, development headers and a C11 compiler.

```sh
python3 -I -B -S -bb -X dev check.py
CC='cc -fstrict-aliasing -Werror -fsigned-char' python3 -I -B -S -bb -X dev check.py
CC='cc -fstrict-aliasing -Werror -funsigned-char' python3 -I -B -S -bb -X dev check.py
```

Use `--checkout DIR` to select a different trusted repository root or
`--module PATH` to load a trusted prebuilt extension for this interpreter.
Use a fresh process for each binary. The test has no timing component.

Every complete reply must equal the ASCII bytes of `json.dumps` on the
pairs sorted by the original Unicode labels, using compact separators and
a final LF. Checking bytes preserves differences in escaping, ordering and
duplicate JSON spellings that a parsed object could hide.

- Test all 128 ASCII codes at every position for lengths 1 through 33,
  plus the empty string. Test all 16,384 adjacent pairs inside one word,
  across the 8-byte boundary and across the start of an overlapping tail.
  Use the strings as values and as distinct labels.
- Move escaped and non-ASCII insertions across unchanged runs near powers
  of two up to 65,536 characters. Keep separate slots for a surrogate
  pair and a supplementary character with the same JSON spelling.
- Cross signed powers of ten through ±10¹⁸. Balance expansions and
  contractions so a wrong offset can survive a total-size check. Exercise
  all two-digit groups at each even decimal offset from 0 through 16.
  Shift the first sorted label by zero through seven bytes when switching
  from text or null to integers of identical encoded widths.
- Force invalid values at each sorted position while earlier numeric,
  ASCII and escaped edits are staged. Check the old and recovered replies,
  repeated clears and retained outputs after the writers are gone.

On macOS arm64, CPython 3.10.22, 3.13.18 and 3.15.3 each passed all three
build variants. Each run covered 120,961 ASCII probes, 5,181 replies,
109 expected rejections and 208 retained replies.

## Portability review

The scanner assumes eight-bit bytes and loads eight ASCII bytes into a
`uint64_t` via `memcpy`, which permits unaligned addresses. For length
`n ≥ 8`, the final load starts at `n − 8`. Earlier loads start at smaller
multiples of eight. Rechecking bytes in the overlap preserves the result.

The direct path requires ASCII. Every byte starts between 0 and 127,
and XOR with either ASCII delimiter keeps it in that interval. The largest
lane addition is 127 + 127 = 254. No carry crosses a byte boundary.
The high bits test whether each byte is at least 32 and differs from
127, 34 and 92. All lanes must pass, so reversing native byte order
preserves the decision. Strings shorter than eight bytes use unsigned
arithmetic. The numeric path checks bounds before negating, so the accepted minimum has a
representable positive magnitude. Digit pairs use byte copies.

The local builds do not test Linux, a big-endian processor or every
compiler. The byte comparison also cannot distinguish a correct slow
fallback from a correct direct copy.
