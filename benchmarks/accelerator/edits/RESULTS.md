# Ordered reductions on snapshots and explicit edits

Each interpreter ran 14 complete streams on Darwin arm64. Each pair of seeds represents one application. The [protocol](PLAN.md) fixes a separate comparison for each input format.

Ratios divide a control median by the API median. Above one favors the API. Wins, ties and losses use unrounded numbers. GM weights each stream equally. The ratio of summed medians gives expensive streams more weight. The faster control is selected separately for each stream and metric with hindsight.

## CPython 3.13.18

### Complete streams

| API | Comparison | Wins | Ties | Losses | GM | Worst and case | Best | Control sum ms | API sum ms | Ratio of sums |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| Snapshots | Full | 4 | 0 | 10 | 0.180× | 0.019× peak/1297843 | 11.035× | 278.0802 | 1,699.8108 | 0.164× |
| Snapshots | MemoFull | 4 | 0 | 10 | 0.507× | 0.212× peak/1297843 | 2.296× | 857.6989 | 1,699.8108 | 0.505× |
| Snapshots | Faster per stream | 2 | 0 | 12 | 0.115× | 0.019× peak/1297843 | 1.223× | 144.6968 | 1,699.8108 | 0.085× |
| Edits | Blocks | 0 | 0 | 14 | 0.283× | 0.095× peak/649103 | 0.687× | 74.9810 | 377.5784 | 0.199× |
| Edits | Specialist | 0 | 0 | 14 | 0.181× | 0.023× peak/1297843 | 0.723× | 67.1810 | 377.5784 | 0.178× |
| Edits | Faster per stream | 0 | 0 | 14 | 0.151× | 0.023× peak/1297843 | 0.626× | 47.7059 | 377.5784 | 0.126× |

### Setup through the first answer

| API | Comparison | Wins | Ties | Losses | GM | Worst and case | Best | Control sum ms | API sum ms | Ratio of sums |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| Snapshots | Full | 0 | 0 | 14 | 0.049× | 0.013× manifest/649103 | 0.786× | 5.6302 | 76.9428 | 0.073× |
| Snapshots | MemoFull | 0 | 0 | 14 | 0.239× | 0.132× manifest/1297843 | 0.826× | 18.1544 | 76.9428 | 0.236× |
| Snapshots | Faster per stream | 0 | 0 | 14 | 0.049× | 0.013× manifest/649103 | 0.786× | 5.6302 | 76.9428 | 0.073× |
| Edits | Blocks | 0 | 0 | 14 | 0.224× | 0.092× invoice/649103 | 0.806× | 17.6347 | 76.8975 | 0.229× |
| Edits | Specialist | 0 | 0 | 14 | 0.094× | 0.023× peak/1297843 | 0.803× | 10.3860 | 76.8975 | 0.135× |
| Edits | Faster per stream | 0 | 0 | 14 | 0.094× | 0.023× peak/1297843 | 0.803× | 10.3860 | 76.8975 | 0.135× |

### Complete snapshots

| Task and seed | Full ms | MemoFull ms | Snapshots ms | Faster control | Complete ratio | Control first ms | API first ms | First ratio |
|---|---:|---:|---:|---|---|---:|---:|---|
| invoice/649103 | 15.5570 | 59.2842 | 198.4465 | Full | 0.078× loss | 0.2406 | 5.0694 | 0.047× loss |
| invoice/1297843 | 15.5161 | 59.0161 | 197.9135 | Full | 0.078× loss | 0.2395 | 5.0367 | 0.048× loss |
| receipts/649103 | 70.0651 | 2.9357 | 6.6857 | MemoFull | 0.439× loss | 1.6210 | 2.0680 | 0.784× loss |
| receipts/1297843 | 69.1529 | 2.8989 | 6.2668 | MemoFull | 0.463× loss | 1.6052 | 2.0424 | 0.786× loss |
| balance/649103 | 20.8799 | 213.1749 | 109.6490 | Full | 0.190× loss | 0.3375 | 16.3262 | 0.021× loss |
| balance/1297843 | 20.9642 | 213.9359 | 111.6740 | Full | 0.188× loss | 0.3482 | 16.1049 | 0.022× loss |
| robot/649103 | 16.7041 | 31.1984 | 13.8516 | Full | 1.206× win | 0.3143 | 2.9891 | 0.105× loss |
| robot/1297843 | 17.1483 | 32.1885 | 14.0213 | Full | 1.223× win | 0.3221 | 2.9879 | 0.108× loss |
| monitor/649103 | 13.8004 | 101.3836 | 431.5337 | Full | 0.032× loss | 0.2356 | 8.9604 | 0.026× loss |
| monitor/1297843 | 13.9676 | 101.3419 | 430.8721 | Full | 0.032× loss | 0.2398 | 8.9403 | 0.027× loss |
| manifest/649103 | 0.7019 | 3.9616 | 13.6498 | Full | 0.051× loss | 0.0162 | 1.2425 | 0.013× loss |
| manifest/1297843 | 0.6997 | 4.0409 | 13.7120 | Full | 0.051× loss | 0.0163 | 1.2439 | 0.013× loss |
| peak/649103 | 1.4653 | 16.2475 | 75.6357 | Full | 0.019× loss | 0.0478 | 1.9688 | 0.024× loss |
| peak/1297843 | 1.4576 | 16.0907 | 75.8991 | Full | 0.019× loss | 0.0460 | 1.9622 | 0.023× loss |

### Explicit splices

| Task and seed | Blocks ms | Specialist ms | Edits ms | Faster control | Complete ratio | Control first ms | API first ms | First ratio |
|---|---:|---:|---:|---|---|---:|---:|---|
| invoice/649103 | 1.2665 | 0.4001 | 6.8000 | Specialist | 0.059× loss | 0.3141 | 5.0870 | 0.062× loss |
| invoice/1297843 | 1.2670 | 0.3945 | 6.7525 | Specialist | 0.058× loss | 0.3121 | 5.0268 | 0.062× loss |
| receipts/649103 | 2.0682 | 1.8843 | 3.0101 | Specialist | 0.626× loss | 1.6621 | 2.0695 | 0.803× loss |
| receipts/1297843 | 2.0373 | 1.8603 | 3.0151 | Specialist | 0.617× loss | 1.6314 | 2.0464 | 0.797× loss |
| balance/649103 | 14.3002 | 9.7009 | 69.1913 | Specialist | 0.140× loss | 2.2525 | 16.2967 | 0.138× loss |
| balance/1297843 | 14.3806 | 9.6675 | 71.0396 | Specialist | 0.136× loss | 2.2639 | 16.0266 | 0.141× loss |
| robot/649103 | 1.8288 | 3.0562 | 4.9141 | Blocks | 0.372× loss | 0.5118 | 2.9990 | 0.171× loss |
| robot/1297843 | 1.8884 | 3.1231 | 4.8934 | Blocks | 0.386× loss | 0.5270 | 2.9763 | 0.177× loss |
| monitor/649103 | 7.3728 | 15.7645 | 22.1328 | Blocks | 0.333× loss | 0.3150 | 8.9659 | 0.035× loss |
| monitor/1297843 | 7.3998 | 16.0210 | 22.1671 | Blocks | 0.334× loss | 0.3493 | 8.9598 | 0.039× loss |
| manifest/649103 | 3.7078 | 0.9205 | 7.6603 | Specialist | 0.120× loss | 0.0771 | 1.2574 | 0.061× loss |
| manifest/1297843 | 3.3948 | 0.9154 | 7.6007 | Specialist | 0.120× loss | 0.0761 | 1.2437 | 0.061× loss |
| peak/649103 | 7.0355 | 1.7396 | 74.2429 | Specialist | 0.023× loss | 0.0477 | 1.9755 | 0.024× loss |
| peak/1297843 | 7.0335 | 1.7331 | 74.1585 | Specialist | 0.023× loss | 0.0460 | 1.9669 | 0.023× loss |

## CPython 3.15.3

### Complete streams

| API | Comparison | Wins | Ties | Losses | GM | Worst and case | Best | Control sum ms | API sum ms | Ratio of sums |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| Snapshots | Full | 4 | 0 | 10 | 0.185× | 0.023× peak/1297843 | 12.293× | 269.8333 | 1,606.9015 | 0.168× |
| Snapshots | MemoFull | 4 | 0 | 10 | 0.541× | 0.237× monitor/649103 | 2.071× | 858.1523 | 1,606.9015 | 0.534× |
| Snapshots | Faster per stream | 2 | 0 | 12 | 0.118× | 0.023× peak/1297843 | 1.125× | 131.3034 | 1,606.9015 | 0.082× |
| Edits | Blocks | 0 | 0 | 14 | 0.295× | 0.111× peak/1297843 | 0.708× | 72.9179 | 353.4181 | 0.206× |
| Edits | Specialist | 2 | 0 | 12 | 0.200× | 0.027× peak/1297843 | 1.114× | 77.5426 | 353.4181 | 0.219× |
| Edits | Faster per stream | 0 | 0 | 14 | 0.157× | 0.027× peak/1297843 | 0.647× | 44.1496 | 353.4181 | 0.125× |

### Setup through the first answer

| API | Comparison | Wins | Ties | Losses | GM | Worst and case | Best | Control sum ms | API sum ms | Ratio of sums |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|
| Snapshots | Full | 0 | 0 | 14 | 0.052× | 0.015× manifest/649103 | 0.813× | 5.5668 | 71.4390 | 0.078× |
| Snapshots | MemoFull | 0 | 0 | 14 | 0.257× | 0.148× manifest/649103 | 0.830× | 18.1345 | 71.4390 | 0.254× |
| Snapshots | Faster per stream | 0 | 0 | 14 | 0.052× | 0.015× manifest/649103 | 0.813× | 5.5668 | 71.4390 | 0.078× |
| Edits | Blocks | 0 | 0 | 14 | 0.232× | 0.106× invoice/649103 | 0.828× | 16.0053 | 71.5875 | 0.224× |
| Edits | Specialist | 0 | 0 | 14 | 0.105× | 0.030× peak/1297843 | 0.819× | 10.4563 | 71.5875 | 0.146× |
| Edits | Faster per stream | 0 | 0 | 14 | 0.105× | 0.030× peak/1297843 | 0.819× | 10.4404 | 71.5875 | 0.146× |

### Complete snapshots

| Task and seed | Full ms | MemoFull ms | Snapshots ms | Faster control | Complete ratio | Control first ms | API first ms | First ratio |
|---|---:|---:|---:|---|---|---:|---:|---|
| invoice/649103 | 12.8819 | 57.1608 | 178.5015 | Full | 0.072× loss | 0.1985 | 4.5546 | 0.044× loss |
| invoice/1297843 | 13.1275 | 58.1353 | 183.7229 | Full | 0.071× loss | 0.2045 | 4.6434 | 0.044× loss |
| receipts/649103 | 72.5198 | 3.0550 | 6.1758 | MemoFull | 0.495× loss | 1.6869 | 2.0746 | 0.813× loss |
| receipts/1297843 | 72.1106 | 3.0455 | 5.8660 | MemoFull | 0.519× loss | 1.6711 | 2.0908 | 0.799× loss |
| balance/649103 | 15.1682 | 218.3838 | 105.4731 | Full | 0.144× loss | 0.2427 | 14.6110 | 0.017× loss |
| balance/1297843 | 15.6761 | 223.9708 | 110.1474 | Full | 0.142× loss | 0.2718 | 14.9969 | 0.018× loss |
| robot/649103 | 15.1766 | 27.8491 | 13.7253 | Full | 1.106× win | 0.2922 | 2.7616 | 0.106× loss |
| robot/1297843 | 15.5875 | 28.5968 | 13.8547 | Full | 1.125× win | 0.2973 | 2.7776 | 0.107× loss |
| monitor/649103 | 16.3946 | 97.5208 | 411.1076 | Full | 0.040× loss | 0.2780 | 8.4905 | 0.033× loss |
| monitor/1297843 | 16.4437 | 97.5711 | 410.9916 | Full | 0.040× loss | 0.2779 | 8.5010 | 0.033× loss |
| manifest/649103 | 0.7010 | 4.2826 | 12.2345 | Full | 0.057× loss | 0.0163 | 1.1154 | 0.015× loss |
| manifest/1297843 | 0.7344 | 4.5133 | 12.6719 | Full | 0.058× loss | 0.0182 | 1.1703 | 0.016× loss |
| peak/649103 | 1.7024 | 17.1782 | 71.9545 | Full | 0.024× loss | 0.0595 | 1.8335 | 0.032× loss |
| peak/1297843 | 1.6090 | 16.8892 | 70.4748 | Full | 0.023× loss | 0.0521 | 1.8177 | 0.029× loss |

### Explicit splices

| Task and seed | Blocks ms | Specialist ms | Edits ms | Faster control | Complete ratio | Control first ms | API first ms | First ratio |
|---|---:|---:|---:|---|---|---:|---:|---|
| invoice/649103 | 1.2779 | 0.4133 | 6.1712 | Specialist | 0.067× loss | 0.3314 | 4.5661 | 0.073× loss |
| invoice/1297843 | 1.3080 | 0.4245 | 6.2739 | Specialist | 0.068× loss | 0.3390 | 4.6404 | 0.073× loss |
| receipts/649103 | 2.1051 | 1.9250 | 2.9745 | Specialist | 0.647× loss | 1.6995 | 2.0754 | 0.819× loss |
| receipts/1297843 | 2.0878 | 1.9356 | 2.9978 | Specialist | 0.646× loss | 1.6960 | 2.0903 | 0.811× loss |
| balance/649103 | 13.2330 | 8.6303 | 62.3867 | Specialist | 0.138× loss | 2.1893 | 14.6668 | 0.149× loss |
| balance/1297843 | 13.6836 | 8.9095 | 67.3859 | Specialist | 0.132× loss | 2.2399 | 15.1588 | 0.148× loss |
| robot/649103 | 1.5642 | 2.4543 | 4.5089 | Blocks | 0.347× loss | 0.4003 | 2.7602 | 0.145× loss |
| robot/1297843 | 1.6040 | 2.5228 | 4.5278 | Blocks | 0.354× loss | 0.4022 | 2.7658 | 0.145× loss |
| monitor/649103 | 6.4273 | 21.1030 | 21.0892 | Blocks | 0.305× loss | 0.4109 | 8.5076 | 0.048× loss |
| monitor/1297843 | 6.5396 | 23.4479 | 21.0408 | Blocks | 0.311× loss | 0.4605 | 8.4600 | 0.054× loss |
| manifest/649103 | 3.5109 | 0.9226 | 6.9116 | Specialist | 0.133× loss | 0.0763 | 1.1090 | 0.069× loss |
| manifest/1297843 | 4.0604 | 0.9637 | 7.2308 | Specialist | 0.133× loss | 0.0834 | 1.1769 | 0.071× loss |
| peak/649103 | 7.7368 | 1.9675 | 69.5587 | Specialist | 0.028× loss | 0.0578 | 1.8095 | 0.032× loss |
| peak/1297843 | 7.7791 | 1.9225 | 70.3602 | Specialist | 0.027× loss | 0.0540 | 1.8009 | 0.030× loss |

## Checked work per complete stream

The two interpreters share these input and work counts. Each cell with a slash lists projection calls and merge calls. MemoFull uses built-ins for some reductions, so zero explicit merges can still require a full pass. The specialist column uses the task-specific units defined in the protocol.

| Task and seed | Replies | Full items | Inserted | Removed | MemoFull | Snapshots | Blocks | Edits | Specialist units |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| invoice/649103 | 65 | 532,705 | 111 | 105 | 532,122 / 0 | 44,851 / 48,575 | 8,303 / 22,393 | 8,303 / 12,128 | 8,303 charges computed |
| invoice/1297843 | 65 | 532,705 | 111 | 105 | 532,123 / 0 | 36,604 / 47,231 | 8,303 / 22,375 | 8,303 / 12,122 | 8,303 charges computed |
| receipts/649103 | 43 | 29,009 | 76 | 72 | 743 / 0 | 743 / 5,161 | 748 / 5,060 | 743 / 2,357 | 748 charges computed |
| receipts/1297843 | 43 | 29,009 | 76 | 72 | 743 / 0 | 743 / 3,954 | 748 / 5,038 | 743 / 2,400 | 748 charges computed |
| balance/649103 | 63 | 1,032,192 | 42,169 | 42,169 | 990,432 / 1,032,129 | 58,546 / 61,754 | 58,553 / 77,985 | 58,546 / 61,754 | 58,553 balance leaves written |
| balance/1297843 | 63 | 1,032,192 | 42,169 | 42,169 | 989,303 / 1,032,129 | 58,227 / 61,746 | 58,553 / 77,985 | 58,227 / 61,746 | 58,553 balance leaves written |
| robot/649103 | 53 | 217,580 | 581 | 581 | 256 / 217,527 | 256 / 6,212 | 4,677 / 9,960 | 256 / 6,212 | 22,411 commands followed |
| robot/1297843 | 53 | 219,266 | 677 | 578 | 256 / 219,213 | 256 / 6,321 | 4,773 / 10,197 | 256 / 6,321 | 22,461 commands followed |
| monitor/649103 | 61 | 737,280 | 14,155 | 14,155 | 2 / 737,220 | 2 / 465,989 | 26,443 / 41,751 | 2 / 28,645 | 700,416 bits split |
| monitor/1297843 | 61 | 737,280 | 14,408 | 14,408 | 2 / 737,220 | 2 / 466,251 | 26,696 / 42,346 | 2 / 28,708 | 700,416 bits split |
| manifest/649103 | 47 | 70,676 | 6,284 | 6,284 | 6,278 / 0 | 6,279 / 9,128 | 7,820 / 11,333 | 6,279 / 9,128 | 7,820 formatted, 67,602 lines joined |
| manifest/1297843 | 47 | 70,676 | 6,284 | 6,284 | 6,278 / 0 | 6,278 / 9,002 | 7,820 / 11,113 | 6,278 / 9,002 | 7,820 formatted, 67,602 lines joined |
| peak/649103 | 33 | 196,608 | 148,992 | 148,992 | 196,565 / 0 | 155,130 / 155,480 | 155,136 / 156,413 | 155,130 / 155,480 | 190,464 readings scanned |
| peak/1297843 | 33 | 196,608 | 148,992 | 148,992 | 196,549 / 0 | 155,131 / 155,531 | 155,136 / 156,602 | 155,131 / 155,531 | 190,464 readings scanned |

Input discovery and conversion are outside this study. A caller with complete snapshots should use the snapshot results. The splice results apply when current offsets and replacements are already available. These synthetic examples on one machine support no universal speed claim.
