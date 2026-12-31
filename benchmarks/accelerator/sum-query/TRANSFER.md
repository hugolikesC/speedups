# The price of one question on a documentation tree

[Transfer design](DOCUMENTS.md) · [First pass](measurements/document-1.jsonl) · [Second pass](measurements/document-2.jsonl) · [Audit](audit_documents.py)

We measured 24 new questions over the metadata of 3,439 Markdown documents. Every one of the 960 commands returned exactly the expected bytes. Each invocation began with a fresh process and a prepared JSON file, created its own working data, printed one integer and exited. The document export, installation and final answer checks are outside the timer. The operating system may keep file pages in memory.

A uses the checked interface. D is the corresponding Python comprehension, X a specialist for the given expression and U the same general command with row validation skipped on known valid data. X has access to the formula in advance. The two passes used the [same versions and wheels](RESULTS.md) as the synthetic study, with reversed order and a change of Python version. These are constructed workloads on one machine.

| Pass | Rival | A total ms | Rival total ms | Rival / A | A wins | Ties | Losses | Min | Max |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | D | 1497.107 | 10762.217 | 7.189× | 24 | 0 | 0 | 3.346× | 23.539× |
| 1 | X | 1497.107 | 1290.384 | 0.862× | 1 | 0 | 23 | 0.718× | 1.052× |
| 1 | U | 1497.107 | 1431.788 | 0.956× | 7 | 0 | 17 | 0.821× | 1.224× |
| 2 | D | 1312.032 | 8638.355 | 6.584× | 24 | 0 | 0 | 3.227× | 19.347× |
| 2 | X | 1312.032 | 1224.479 | 0.933× | 4 | 0 | 20 | 0.741× | 1.240× |
| 2 | U | 1312.032 | 1364.583 | 1.040× | 13 | 0 | 11 | 0.885× | 1.210× |

Times are sums of the 24 per-job medians. Each median covers five fresh launches. Ratios above one favor A. The predefined test for each rival requires twofold savings in aggregate in both passes and at most a 10% loss on any individual job.

* A passed this target against D.
* A missed this target against X.
* A missed this target against U.

## Pass 1 in milliseconds

The pair count is before any condition. The same row can appear on both sides when the question compares a table with itself.

| Job | Tables | Pairs | A | D | X | U | D/A | X/A |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [D](corpus/D/README.md) | folders × lengths | 10,891,712 | 60.425 | 413.035 | 58.821 | 64.186 | 6.835× | 0.973× |
| [G](corpus/G/README.md) | pages × pages2 | 11,826,721 | 69.954 | 275.215 | 51.579 | 60.387 | 3.934× | 0.737× |
| [R](corpus/R/README.md) | sections × sections2 | 11,826,721 | 59.664 | 841.517 | 50.229 | 57.171 | 14.104× | 0.842× |
| [V](corpus/V/README.md) | traffic × traffic2 | 11,826,721 | 60.715 | 268.721 | 52.962 | 57.768 | 4.426× | 0.872× |
| [AA](corpus/AA/README.md) | pages × counts | 11,826,721 | 57.617 | 230.585 | 54.000 | 62.449 | 4.002× | 0.937× |
| [AE](corpus/AE/README.md) | lengths × lengths2 | 15,618,304 | 72.389 | 376.558 | 51.969 | 59.489 | 5.202× | 0.718× |
| [AM](corpus/AM/README.md) | layout × layout2 | 11,826,721 | 70.102 | 491.333 | 56.290 | 58.266 | 7.009× | 0.803× |
| [AN](corpus/AN/README.md) | layout × layout2 | 11,826,721 | 60.409 | 384.758 | 56.666 | 59.132 | 6.369× | 0.938× |
| [AS](corpus/AS/README.md) | sections × sections2 | 11,826,721 | 61.943 | 483.006 | 54.835 | 59.454 | 7.798× | 0.885× |
| [AY](corpus/AY/README.md) | pages × counts | 11,826,721 | 65.061 | 231.475 | 55.344 | 61.270 | 3.558× | 0.851× |
| [BD](corpus/BD/README.md) | lengths × lengths2 | 15,618,304 | 68.395 | 369.769 | 52.028 | 60.457 | 5.406× | 0.761× |
| [BH](corpus/BH/README.md) | pages × pages2 | 11,826,721 | 59.500 | 434.313 | 62.569 | 58.450 | 7.299× | 1.052× |
| [BJ](corpus/BJ/README.md) | sections × sections2 | 11,826,721 | 60.282 | 937.364 | 48.809 | 54.784 | 15.550× | 0.810× |
| [BO](corpus/BO/README.md) | folders × traffic | 9,477,884 | 58.898 | 197.061 | 44.517 | 67.374 | 3.346× | 0.756× |
| [BP](corpus/BP/README.md) | pages × pages2 | 11,826,721 | 59.874 | 476.203 | 53.624 | 61.840 | 7.953× | 0.896× |
| [BQ](corpus/BQ/README.md) | traffic × traffic2 | 11,826,721 | 52.442 | 288.544 | 47.243 | 55.688 | 5.502× | 0.901× |
| [BT](corpus/BT/README.md) | layout × layout2 | 11,826,721 | 60.262 | 329.738 | 58.532 | 73.756 | 5.472× | 0.971× |
| [BU](corpus/BU/README.md) | counts × counts2 | 11,826,721 | 62.340 | 368.224 | 53.067 | 52.035 | 5.907× | 0.851× |
| [BW](corpus/BW/README.md) | sections × sections2 | 11,826,721 | 60.908 | 1433.729 | 53.648 | 58.304 | 23.539× | 0.881× |
| [BY](corpus/BY/README.md) | lengths × lengths2 | 15,618,304 | 61.009 | 353.200 | 57.936 | 58.405 | 5.789× | 0.950× |
| [CI](corpus/CI/README.md) | sections × sections2 | 11,826,721 | 60.408 | 398.980 | 53.623 | 57.879 | 6.605× | 0.888× |
| [CJ](corpus/CJ/README.md) | folders × counts | 9,477,884 | 67.422 | 661.954 | 49.527 | 55.350 | 9.818× | 0.735× |
| [CO](corpus/CO/README.md) | traffic × pages | 11,826,721 | 65.413 | 249.079 | 62.325 | 54.765 | 3.808× | 0.953× |
| [CR](corpus/CR/README.md) | traffic × traffic2 | 11,826,721 | 61.672 | 267.857 | 50.240 | 63.128 | 4.343× | 0.815× |

## Pass 2 in milliseconds

The pair count is before any condition. The same row can appear on both sides when the question compares a table with itself.

| Job | Tables | Pairs | A | D | X | U | D/A | X/A |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [D](corpus/D/README.md) | folders × lengths | 10,891,712 | 49.527 | 357.573 | 44.298 | 57.876 | 7.220× | 0.894× |
| [G](corpus/G/README.md) | pages × pages2 | 11,826,721 | 58.144 | 205.506 | 51.703 | 55.886 | 3.534× | 0.889× |
| [R](corpus/R/README.md) | sections × sections2 | 11,826,721 | 53.096 | 747.391 | 59.697 | 55.790 | 14.076× | 1.124× |
| [V](corpus/V/README.md) | traffic × traffic2 | 11,826,721 | 55.252 | 203.138 | 54.499 | 62.144 | 3.677× | 0.986× |
| [AA](corpus/AA/README.md) | pages × counts | 11,826,721 | 53.951 | 199.524 | 49.668 | 52.659 | 3.698× | 0.921× |
| [AE](corpus/AE/README.md) | lengths × lengths2 | 15,618,304 | 55.437 | 267.304 | 47.640 | 54.568 | 4.822× | 0.859× |
| [AM](corpus/AM/README.md) | layout × layout2 | 11,826,721 | 57.205 | 397.161 | 48.674 | 63.591 | 6.943× | 0.851× |
| [AN](corpus/AN/README.md) | layout × layout2 | 11,826,721 | 53.536 | 317.428 | 49.687 | 52.815 | 5.929× | 0.928× |
| [AS](corpus/AS/README.md) | sections × sections2 | 11,826,721 | 53.425 | 387.904 | 43.570 | 64.639 | 7.261× | 0.816× |
| [AY](corpus/AY/README.md) | pages × counts | 11,826,721 | 55.684 | 200.491 | 49.935 | 61.662 | 3.601× | 0.897× |
| [BD](corpus/BD/README.md) | lengths × lengths2 | 15,618,304 | 59.450 | 263.053 | 57.654 | 52.614 | 4.425× | 0.970× |
| [BH](corpus/BH/README.md) | pages × pages2 | 11,826,721 | 57.692 | 359.874 | 51.382 | 51.920 | 6.238× | 0.891× |
| [BJ](corpus/BJ/README.md) | sections × sections2 | 11,826,721 | 53.023 | 803.698 | 49.343 | 56.597 | 15.158× | 0.931× |
| [BO](corpus/BO/README.md) | folders × traffic | 9,477,884 | 53.376 | 172.257 | 47.413 | 52.929 | 3.227× | 0.888× |
| [BP](corpus/BP/README.md) | pages × pages2 | 11,826,721 | 56.800 | 393.611 | 49.306 | 56.460 | 6.930× | 0.868× |
| [BQ](corpus/BQ/README.md) | traffic × traffic2 | 11,826,721 | 48.610 | 211.442 | 60.258 | 51.421 | 4.350× | 1.240× |
| [BT](corpus/BT/README.md) | layout × layout2 | 11,826,721 | 54.749 | 230.627 | 53.322 | 62.005 | 4.212× | 0.974× |
| [BU](corpus/BU/README.md) | counts × counts2 | 11,826,721 | 53.948 | 288.419 | 49.355 | 52.934 | 5.346× | 0.915× |
| [BW](corpus/BW/README.md) | sections × sections2 | 11,826,721 | 57.479 | 1112.062 | 51.276 | 58.234 | 19.347× | 0.892× |
| [BY](corpus/BY/README.md) | lengths × lengths2 | 15,618,304 | 56.884 | 265.596 | 53.084 | 62.398 | 4.669× | 0.933× |
| [CI](corpus/CI/README.md) | sections × sections2 | 11,826,721 | 51.781 | 319.569 | 48.496 | 51.428 | 6.172× | 0.937× |
| [CJ](corpus/CJ/README.md) | folders × counts | 9,477,884 | 50.822 | 522.033 | 55.120 | 56.041 | 10.272× | 1.085× |
| [CO](corpus/CO/README.md) | traffic × pages | 11,826,721 | 57.351 | 209.945 | 42.508 | 64.088 | 3.661× | 0.741× |
| [CR](corpus/CR/README.md) | traffic × traffic2 | 11,826,721 | 54.810 | 202.749 | 56.590 | 53.882 | 3.699× | 1.032× |
