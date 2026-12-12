# A complete JSON document after every change

Imagine a build service with a hundred jobs on its dashboard. Only one job has finished since the last refresh. The caller still needs a complete answer in a stable order. A version number can tell the writer that the other 99 jobs still have exactly the same contents. What can a program save when it has to return all the bytes anyway?

## A decision before testing

We gave six encoders the same contract. Sort labels by raw Unicode text, preserve member order in each payload, use compact ASCII JSON and end with one line feed. The producer supplies a mapping from labels to immutable version IDs and a second mapping from IDs to ordinary JSON values. Different names can use one version. If anything about the encoded value changes, even the order of two members, the producer must issue a new ID.

We [froze the programs](sources.json) before inspecting the generators. On ten development streams F took 6.052 ms in total, just ahead of B at 6.176 ms. We [committed to F](CHOICE.md) before opening six new families. They included inventory, build results and sensor reports. Each family supplied two scenarios and each scenario ran with two seeds. These are 24 related streams with 538 complete replies and 6,225,742 output bytes.

F saves the order of the names and remembers escaped pieces of the latest answer. On a light update it can replace just the affected fragments. A value that moves to another label can sometimes carry its encoded form with it. On widespread replacement, a single full call to the JSON encoder can cost less than maintaining an index.

## A stronger comparison changes the answer

On CPython 3.13 the faster of two direct methods per stream took 48.244 ms in total, versus 15.730 ms for F. The [test results](RESULTS.md) give F a win over both direct approaches and a simple row cache on every stream on three Python versions. F was the fastest of all six candidates on only 11 of 24 streams on 3.13. A specialist could do better in some cases.

The [follow-up](transfer/RESULTS.md) used a more efficient direct method, including a bound encoder with cycle checks disabled on these acyclic inputs. It also measured the installable [SnapshotEncoder](../../docs/snapshots.md), which uses public JSON calls and normal cycle checks. On the same 24 streams the direct method took 35.719 ms, F took 15.161 ms and the package took 20.396 ms. The package won 14 streams. On 3.15 it again won 14, with a 1.52-fold overall gain.

What if we have ordinary dictionaries without IDs? Scanning every value to identify unchanged records cost more overall than direct formatting on both interpreters. Real applications should account for where a trustworthy version comes from.

## How much a real input helps

The line and outline reports from Requests, Flask, pytest and this repository already have an identifier for each file’s content. On these eight prepared streams the package won every comparison on 3.13. The total fell from 39.687 to 11.753 ms. Initial answers alone went the other way, from 2.496 to 5.245 ms. The timing covers the output step after preparing the inputs. It excludes Git, parsing and transmission.

A [separate test](verification/README.md) also explains why the update order matters. One exceptional change followed by 95 references to a new shared payload made the old package encode that payload 95 times. Move the exception one place and it encoded it once. The repair handles all 96 placements with one encoding. A deliberately difficult set of distinct IDs with the same integer hash also shows the cost of the extra lookup table.

All totals are sums of stream medians. The first comparison uses 16 measured rounds after a warm pass. The follow-up uses eight. F can use a private CPython encoder helper. Both include setup, every document and release of the encoder. To see what happens when the producer knows only insertions, replacements and removals, see the [edit feed study](edits/PLAN.md).
