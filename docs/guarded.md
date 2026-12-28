# Find a literal marker unless it follows another literal

A template might recognize `@name` as a substitution while treating `@@name` as quoted. Use a literal marker, a forbidden immediate predecessor and trusted regular-expression source for the rest of the token.

~~~python
from speedups.guarded import compile_guarded

mentions = compile_guarded("@", "@", r"(?P<key>[A-Za-z_][A-Za-z_0-9]*)")
text = "@user sent @@quoted to @queue"
assert [m["key"] for m in mentions.finditer(text)] == ["user", "queue"]
~~~

All arguments must be plain strings or all must be plain bytes. The marker and predecessor are nonempty and interpreted literally. The suffix can be empty. Supply a trusted pattern fragment that can run inside a noncapturing group. Use scoped flags inside the suffix if needed. Standard Python regular expression rules apply. The result is a compiled pattern with a different source string.

## Why moving the guard works

The ordinary spelling of the example is `(?<!@)@(?P<key>[A-Za-z_][A-Za-z_0-9]*)`. After a literal `@` has matched, the same test can look back two characters for `@@`. That gives the engine a literal at the beginning of the expression. It can search for candidate markers before doing the extra check.

For a marker M and excluded prefix P, the reference rejects a position if the characters immediately before M equal P. At the end of a successful M, the final characters are already known to be M. The text ending there equals P followed by M exactly when the original guard rejects. Both tests also agree at the left edge of the string. The rewritten guard consumes no extra characters and adds no captures. The suffix begins in the same place and match offsets stay unchanged.

Even a rejected marker can overlap the next match.

~~~python
pattern = compile_guarded(b"aa", b"b", b"")
assert pattern.search(b"baaa").span() == (2, 4)
~~~

A manual search that advanced by two after the first rejected marker would miss that match. The compiled expression handles this through the usual engine search rules.

## When it helps

Try long documents with relatively few marker positions. Measure matching and the surrounding work together. Compiling on every call, a dense marker or an expensive suffix can dominate savings. This helper handles an explicit pattern shape. It cannot determine whether a general expression is efficient or whether a given transformation preserves arbitrary assertions. The [complete-page comparison](../benchmarks/paths/complete/PLAN.md) measures the effect alongside several ways of checking file paths.
