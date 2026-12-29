# Reusing an input cycle or a prepared value

A print queue puts twelve tickets on a sheet. Preparation divides a
zero-based ticket number by twelve and discards the remainder. The final
step formats a one-based sheet label. Tickets 12 through 23 are distinct
requests that all need the same label, "sheet 2".

Jobs of up to 16 items use direct maps. For longer jobs, the first check
looks for a return to the initial input within a quarter of the job, up to
4,096 positions. It verifies a proposed period against every remaining
position, including any partial cycle. Only then can it evaluate one cycle
and repeat its replies. An adjacent repeat or a failed period suggests
caching the complete calculation by input. Otherwise the lookup uses the
prepared value, which can recover reuse across distinct tickets.

The lookup starts with a dictionary while computing the requested prefix
in order. It samples one eighth of the work, with a minimum of 16 and a
maximum of 4,096 positions. Below one hit per eight requests it maps the
rest directly. If all hits repeat the preceding eligible key, it keeps only
the last eligible key and answer. Other recurring workloads keep the
dictionary, which stops admitting keys at 4,096 entries. All state is local
to the call.

Each comparison and lookup requires the same exact built-in integer, text
or bytes type as the first key at that stage. Other keys go through the
callback without hashing or comparison. Results are never tested for truth.
Each answer is resolved before preparing the next position. A callback
raising StopIteration becomes RuntimeError, including when map signals the
error by ending early. Other exceptions propagate.

The prefix can miss late repetition or favor the wrong stage. Even a
successful lookup can cost more than a cheap final step. A proposed cycle
that fails near the end adds a nearly complete input scan.
