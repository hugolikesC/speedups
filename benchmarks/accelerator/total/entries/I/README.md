# Two checks before caching a batch

`run` assumes pure, total callbacks and one exact primitive key type per stage. Batches below 32 use nested maps directly.

A uniform input needs one result. Otherwise, a prefix and spaced samples suggest whether to group raw inputs. A mostly distinct group table is discarded. Remaining groups are computed once and expanded in input order.

The second stage consumes a short prepared prefix once. A uniform prefix supplies one reusable answer. A diverse prefix favors streaming. Other repeats trigger a local dictionary, abandoned when over seven eighths of a 512-key block are new. Neither table hashes final answers, even large ones. Every reuse requires equal keys.

A misleading prefix can cost work. For 4,096 distinct integers, preparing 256 distinct keys first and then only the first key leaves every second-stage call intact.
