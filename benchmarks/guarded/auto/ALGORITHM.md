# Put the literal before the assertions

`literal_first.compile_auto` takes the same arguments as `re.compile`.
Use it once when preparing a trusted expression. It returns an ordinary
compiled pattern. Subsequent matching uses Python's regex engine directly.

~~~python
from literal_first import compile_auto

pattern = compile_auto(r"(?<=:)(?=ID-[0-9]{3})ID-(?P<value>[0-9]+)")
text = "a:ID-125 b:ID-42 ID-971"
assert [(m.span(), m["value"]) for m in pattern.finditer(text)] == [
    ((2, 8), "125")
]
~~~

## Transformation and proof

Write the first branch as **A M S**. A is a nonempty sequence of
unquantified zero-width assertions. M consists of one or more required,
case-sensitive literal atoms without groups. S denotes the rest of this
branch. Later top-level alternatives stay untouched.

~~~text
A M S    →    M (?<= A M ) S
~~~

Spaces in the sketch are for readability. For example,
`\bword\b` becomes `word(?<=\bword)\b`. The transformation can expose
a literal prefix for the regex engine to search. Several assertions
share one extra positive lookbehind. A lookahead inside A can inspect
the text beyond the end of the marker.

Consider any candidate start i with the same search limits and the same
incoming capture state. Let w be the literal width.

- If M cannot match at i, neither branch can succeed. No failing
  branch commits its tentative captures to later alternatives.
- Otherwise, the promoted M consumes exactly w characters or bytes
  without changing any capture. At i+w the new lookbehind has fixed
  width w because A is zero-width. It therefore starts at i. It runs
  the same assertions with the same preceding context, original
  document and end limit. This also preserves assertions that read
  before the search's `pos`. No slice changes anchor semantics.
- If A succeeds, the literal inside the lookbehind succeeds exactly as
  the first copy did. Every assertion is atomic with respect to a
  later suffix failure. The extra assertion introduces no capture and
  removes no choice that could have been revisited. The engine reaches
  S at i+w with the original captures, including those inside positive
  assertions. Their spans may extend before or after the whole match.
  The literal copies have no groups, so all numbers, names and suffix
  references keep their meaning.

This proves equivalence at each start and preserves branch priority.
The normal engine chooses successive starts, including overlapping
retries after a failure and empty alternatives elsewhere. No manual
advancement rule is needed.

## Scope and costs

The scanner recognizes the four lookaround forms, word boundaries and
anchors. It balances parentheses and character classes while skipping
escapes. It declines uncertain constructs in that prefix, including
comments, scoped flags and Unicode name escapes. The literal run accepts
ordinary literal characters, escaped ASCII punctuation, literal control
escapes and fixed hex or Unicode escapes. It moves at most 32 atoms.
It leaves an atom with an attached quantifier in the suffix. A following
comment can hide a quantifier, so the scanner also stops short of an
uncertain group opener. For instance, the `a` in
`(?=a)a(?#ignored)?b` is optional and cannot be promoted.

The prototype preserves a leading absolute start anchor or ordinary
non-multiline caret. It declines global case folding, verbose, locale,
debug and other flags outside ASCII, Unicode, DOTALL and MULTILINE.
It handles plain str and bytes sources. Byte scanning uses Latin-1 as
a reversible one-symbol-per-byte representation.

Compilation validates the original first. Invalid source retains the
ordinary error. The prototype attempts at most one additional compilation,
checks group counts, names and flags, then falls back to the original if
the transformation is unsupported. For example, a reference to a group
defined in the same lookbehind can be illegal in Python even when the
original compiled. Both valid patterns can occupy the standard regex
cache. There is no separate application cache.

A successful rewrite deliberately changes `.pattern`, including the
source visible through a match's `.re`. Code that depends on pattern
identity, spelling, warning locations, debugging or serialized form
should keep the original. Matching assumes a stable subject. Callbacks
can use the observed groups and positions. Equivalent results do not
imply equal running time. Extra setup, dense markers and cheap checks
can outweigh any reduction in candidate starts.

## Check locally

~~~sh
python3 -I -B -S -bb check.py
python3 -I -B -S -bb check.py --stress
~~~

The suite compares with plain `re.compile` across search, match,
fullmatch, finditer, findall, split, sub, subn, group expansion, typed
text and byte inputs, captures, overlapping starts and varying pos and
endpos. It exercises fallbacks and invalid-source errors. On older
Python versions that reject replacement expansion on memoryview
inputs, the test compares the exception. The optional stress pass adds
generated conditional and backreference combinations. The suite does
not measure elapsed time.
