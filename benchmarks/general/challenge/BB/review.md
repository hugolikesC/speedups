# Eager patches for grouped previews

Repeated controls transfer well to independent rows in a stable order.
The submitted method extends a group's results only as far as a request
can see. The challenger instead stores complete scatter patches of
`(row index, result)` pairs. It applies changed patches to a list and
freezes one tuple per admitted profile. Subsequent prefixes can slice
that tuple directly. This removes local prefix searches, coverage tracking
and repeated freezing when previews grow under the same settings.

Every active tuple covers all records. Rows in other groups retain their
values because they depend only on their own setting. Direct replies leave
this invariant intact. Tiny prefixes below one eighth of the record count
bypass indexing. Each group's cache clears before adding a seventeenth
setting. This bounds the total patch pairs by 16 times the row count.
Materializing a new full tuple still costs linear work, and a setting
change can evaluate hidden rows. Short previews and costly callbacks
therefore favor lazy coverage.

**Main failure case.** The diagnostic scan changes every group's code
on each request without revisiting it. No requested record and code
pair repeats. Direct evaluation already performs only one count per
output. Group indexing, novelty checks and caches cannot reduce that
number. The challenger can even do extra work on its initial full
preview. Compare against direct on scans and both caching strategies
on repeated groups. These observations establish no timing result.
