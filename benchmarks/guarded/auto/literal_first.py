"""Conservative literal-prefix promotion for trusted, ordinary re patterns."""

import re

__all__ = ("compile_auto",)

_ALLOWED = int(re.ASCII | re.UNICODE | re.DOTALL | re.MULTILINE)
_ASSERT = ("(?=", "(?!", "(?<=", "(?<!")
_KNOWN = (*_ASSERT, "(?:", "(?P<", "(?P=", "(?>", "(?(")


def _group_end(s, i):
    """Return the end of an assertion, declining uncertain lexical syntax."""
    depth = 0
    while i < len(s):
        c = s[i]
        i += 1
        if c == "\\":
            if s.startswith("N", i):
                return None
            i += 1
        elif c == "[":
            i += s.startswith("^", i)
            i += s.startswith("]", i)
            while i < len(s) and s[i] != "]":
                if s[i] == "[" or s.startswith("\\N", i):
                    return None
                i += 2 if s[i] == "\\" else 1
            i += 1
        elif c == "(":
            # In particular, no comments or scope changes inside the prefix.
            if s.startswith("?", i) and not s.startswith(_KNOWN, i-1):
                return None
            depth += 1
        elif c == ")":
            depth -= 1
            if not depth:
                return i
    return None


def _assertion_run(s):
    i = 0
    while i < len(s):
        if s.startswith(_ASSERT, i):
            i = _group_end(s, i)
            if i is None:
                return 0
        elif s.startswith((r"\b", r"\B", r"\A", r"\Z", r"\z"), i):
            i += 2
        elif s[i] in "^$":
            i += 1
        else:
            break
    return i


def _literal_run(s, start):
    i = start
    # Bound the extra literal copy. Leave a quantified atom in the suffix.
    for _ in range(32):
        if i == len(s) or s[i] in ".^$*+?{}[]|()":
            break
        j = i+1
        if s[i] == "\\":
            code = s[j]
            if code in "xuU":
                j += {"x": 3, "u": 5, "U": 9}[code]
            elif code in "afnrtv" or (code.isascii() and not code.isalnum()):
                j += 1
            else:
                break
        if j < len(s) and s[j] in "*+?{":
            break
        # A skipped regex comment can conceal an attached quantifier.
        if s.startswith("(?", j) and not s.startswith(_KNOWN, j):
            break
        i = j
    return i


def compile_auto(pattern, flags=0):
    """Try A M S -> M (?<= A M ) S for leading zero-width assertions A.

    Accept the same arguments as re.compile and return a native pattern.
    The original compile validates syntax. Unsupported shapes retain that
    pattern unchanged. A successful promotion changes .pattern.
    """
    original = re.compile(pattern, flags)
    raw = original.pattern
    if type(raw) not in (str, bytes) or original.flags & ~_ALLOWED:
        return original
    s = raw.decode("latin-1") if type(raw) is bytes else raw
    if s.startswith(r"\A") or (s.startswith("^") and not original.flags & re.MULTILINE):
        return original  # Preserve a direct start-of-string search.
    i = _assertion_run(s)
    if not i:
        return original
    j = _literal_run(s, i)
    if j == i:
        return original

    # s[:j] is exactly A M. The second copy of M has no captures and
    # puts the original assertions back at the start of the first M.
    candidate = s[i:j] + "(?<=" + s[:j] + ")" + s[j:]
    if type(raw) is bytes:
        candidate = candidate.encode("latin-1")
    try:
        result = re.compile(candidate, original.flags)
    except (re.error, OverflowError, RecursionError, Warning):
        # A backreference legal outside a lookbehind can be illegal inside it.
        return original
    if (result.flags, result.groups, result.groupindex) != (
            original.flags, original.groups, original.groupindex):
        return original
    return result
