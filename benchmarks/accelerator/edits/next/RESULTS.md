# Checked ordered reductions on two fresh seeds

The [plan](PLAN.md) compares 14 streams per runtime on Darwin arm64. Each interface has its own controls and original package path. A ratio above one favors the named method. The comparison uses reference time divided by method time. The faster control is chosen in hindsight for each stream and metric.

## Upgrade criteria

Each backend must clear every complete-stream row against the original. The minimum geometric mean and ratio of summed medians are both 1.20×. Every individual ratio must be at least 0.80×. Decisions use exact unrounded arithmetic.

| Backend | 3.13 snapshots | 3.13 splices | 3.15 snapshots | 3.15 splices | Overall |
|---|---|---|---|---|---|
| Python | pass | pass | pass | pass | pass |
| Native | pass | pass | pass | pass | pass |

A qualifying upgrade can still lose to a simpler control. GM gives equal weight to each stream. Sums give greater weight to costly streams. The per-stream tables report complete medians in milliseconds. Timings include construction through release and every reply. Input preparation, compiler invocation and native loading are outside the clock.

## CPython 3.13.18

### Complete streams

| Method | Reference | Wins / ties / losses | GM | Worst | Ref sum ms | Method sum ms | Ratio of sums |
|---|---|---:|---:|---|---:|---:|---:|
| Snapshots | Faster of Full, MemoFull | 2 / 0 / 12 | 0.113× | 0.019× peak/3961121 | 143.2922 | 1725.3741 | 0.083× |
| PythonSnapshots | Snapshots | 14 / 0 / 0 | 3.723× | 1.599× peak/2037883 | 1725.3741 | 305.2055 | 5.653× |
| PythonSnapshots | Faster of Full, MemoFull | 4 / 0 / 10 | 0.422× | 0.031× peak/2037883 | 143.2922 | 305.2055 | 0.469× |
| NativeSnapshots | Snapshots | 14 / 0 / 0 | 8.336× | 2.416× receipts/2037883 | 1725.3741 | 131.7213 | 13.099× |
| NativeSnapshots | Faster of Full, MemoFull | 9 / 0 / 5 | 0.944× | 0.065× peak/3961121 | 143.2922 | 131.7213 | 1.088× |
| Edits | Faster of Blocks, Specialist | 0 / 0 / 14 | 0.150× | 0.023× peak/2037883 | 47.8854 | 382.5683 | 0.125× |
| PythonEdits | Edits | 14 / 0 / 0 | 1.592× | 1.059× receipts/2037883 | 382.5683 | 223.5155 | 1.712× |
| PythonEdits | Faster of Blocks, Specialist | 0 / 0 / 14 | 0.239× | 0.039× peak/2037883 | 47.8854 | 223.5155 | 0.214× |
| NativeEdits | Edits | 14 / 0 / 0 | 2.675× | 1.188× receipts/2037883 | 382.5683 | 114.5381 | 3.340× |
| NativeEdits | Faster of Blocks, Specialist | 4 / 0 / 10 | 0.402× | 0.081× peak/2037883 | 47.8854 | 114.5381 | 0.418× |

### Setup through the first retained answer

| Method | Reference | Wins / ties / losses | GM | Worst | Ref sum ms | Method sum ms | Ratio of sums |
|---|---|---:|---:|---|---:|---:|---:|
| Snapshots | Faster of Full, MemoFull | 0 / 0 / 14 | 0.049× | 0.013× manifest/3961121 | 5.7395 | 77.5828 | 0.074× |
| PythonSnapshots | Snapshots | 14 / 0 / 0 | 1.892× | 1.041× receipts/2037883 | 77.5828 | 39.0423 | 1.987× |
| PythonSnapshots | Faster of Full, MemoFull | 0 / 0 / 14 | 0.093× | 0.018× manifest/3961121 | 5.7395 | 39.0423 | 0.147× |
| NativeSnapshots | Snapshots | 14 / 0 / 0 | 3.409× | 1.157× receipts/2037883 | 77.5828 | 20.8219 | 3.726× |
| NativeSnapshots | Faster of Full, MemoFull | 0 / 0 / 14 | 0.167× | 0.033× manifest/3961121 | 5.7395 | 20.8219 | 0.276× |
| Edits | Faster of Blocks, Specialist | 0 / 0 / 14 | 0.095× | 0.024× peak/2037883 | 10.5713 | 78.2493 | 0.135× |
| PythonEdits | Edits | 14 / 0 / 0 | 1.903× | 1.039× receipts/2037883 | 78.2493 | 39.1707 | 1.998× |
| PythonEdits | Faster of Blocks, Specialist | 0 / 0 / 14 | 0.181× | 0.069× peak/2037883 | 10.5713 | 39.1707 | 0.270× |
| NativeEdits | Edits | 14 / 0 / 0 | 3.426× | 1.144× receipts/2037883 | 78.2493 | 20.9037 | 3.743× |
| NativeEdits | Faster of Blocks, Specialist | 0 / 0 / 14 | 0.327× | 0.097× peak/2037883 | 10.5713 | 20.9037 | 0.506× |

### Complete snapshots

| Task / seed | Full | MemoFull | Snapshots | Python | Native | Python vs old | Native vs old | Python vs faster control | Native vs faster control |
|---|---:|---:|---:|---:|---:|---|---|---|---|
| invoice/2037883 | 15.5129 | 61.0731 | 201.1359 | 10.9122 | 3.2421 | 18.432× win | 62.038× win | 1.422× win | 4.785× win |
| invoice/3961121 | 15.0696 | 58.4953 | 199.3898 | 10.9262 | 3.2098 | 18.249× win | 62.119× win | 1.379× win | 4.695× win |
| receipts/2037883 | 69.4212 | 2.9612 | 6.4065 | 3.3634 | 2.6514 | 1.905× win | 2.416× win | 0.880× loss | 1.117× win |
| receipts/3961121 | 73.9034 | 3.0579 | 6.8323 | 3.5174 | 2.7917 | 1.942× win | 2.447× win | 0.869× loss | 1.095× win |
| balance/2037883 | 20.8219 | 215.3250 | 111.2408 | 51.2976 | 19.6506 | 2.169× win | 5.661× win | 0.406× loss | 1.060× win |
| balance/3961121 | 20.6438 | 213.9637 | 116.2007 | 56.6730 | 22.7347 | 2.050× win | 5.111× win | 0.364× loss | 0.908× loss |
| robot/2037883 | 16.3141 | 30.6394 | 13.6543 | 5.5561 | 1.8692 | 2.458× win | 7.305× win | 2.936× win | 8.728× win |
| robot/3961121 | 16.5323 | 31.1033 | 13.7864 | 5.5670 | 1.9271 | 2.476× win | 7.154× win | 2.970× win | 8.579× win |
| monitor/2037883 | 14.0445 | 101.0903 | 436.7124 | 23.2211 | 9.8377 | 18.807× win | 44.392× win | 0.605× loss | 1.428× win |
| monitor/3961121 | 13.9659 | 101.2513 | 438.4188 | 23.3961 | 9.6762 | 18.739× win | 45.309× win | 0.597× loss | 1.443× win |
| manifest/2037883 | 0.7008 | 4.0613 | 13.6283 | 7.6853 | 4.3486 | 1.773× win | 3.134× win | 0.091× loss | 0.161× loss |
| manifest/3961121 | 0.6965 | 4.0376 | 13.6439 | 7.6492 | 4.3775 | 1.784× win | 3.117× win | 0.091× loss | 0.159× loss |
| peak/2037883 | 1.4893 | 16.3413 | 76.6816 | 47.9657 | 22.6272 | 1.599× win | 3.389× win | 0.031× loss | 0.066× loss |
| peak/3961121 | 1.4814 | 16.3340 | 77.6423 | 47.4753 | 22.7774 | 1.635× win | 3.409× win | 0.031× loss | 0.065× loss |

### Explicit splices

| Task / seed | Blocks | Specialist | Edits | Python | Native | Python vs old | Native vs old | Python vs faster control | Native vs faster control |
|---|---:|---:|---:|---:|---:|---|---|---|---|
| invoice/2037883 | 1.2857 | 0.3993 | 6.8391 | 3.2324 | 1.9239 | 2.116× win | 3.555× win | 0.124× loss | 0.208× loss |
| invoice/3961121 | 1.2829 | 0.4098 | 6.8124 | 3.2418 | 1.9423 | 2.101× win | 3.507× win | 0.126× loss | 0.211× loss |
| receipts/2037883 | 2.0582 | 1.8828 | 3.0433 | 2.8751 | 2.5612 | 1.059× win | 1.188× win | 0.655× loss | 0.735× loss |
| receipts/3961121 | 2.2002 | 1.9441 | 3.2495 | 3.0446 | 2.6909 | 1.067× win | 1.208× win | 0.639× loss | 0.722× loss |
| balance/2037883 | 14.4964 | 9.7423 | 69.7700 | 36.8093 | 17.3038 | 1.895× win | 4.032× win | 0.265× loss | 0.563× loss |
| balance/3961121 | 14.6835 | 9.7950 | 73.9040 | 43.5147 | 20.5170 | 1.698× win | 3.602× win | 0.225× loss | 0.477× loss |
| robot/2037883 | 1.8514 | 3.0411 | 4.7814 | 2.8684 | 1.7383 | 1.667× win | 2.751× win | 0.645× loss | 1.065× win |
| robot/3961121 | 1.8585 | 3.0311 | 4.8335 | 2.8974 | 1.7794 | 1.668× win | 2.716× win | 0.641× loss | 1.044× win |
| monitor/2037883 | 7.3302 | 16.0262 | 22.5147 | 11.6458 | 6.5807 | 1.933× win | 3.421× win | 0.629× loss | 1.114× win |
| monitor/3961121 | 7.3364 | 16.0328 | 22.2613 | 11.7284 | 6.5963 | 1.898× win | 3.375× win | 0.626× loss | 1.112× win |
| manifest/2037883 | 3.7282 | 0.9128 | 7.6435 | 6.3863 | 4.0808 | 1.197× win | 1.873× win | 0.143× loss | 0.224× loss |
| manifest/3961121 | 3.6748 | 0.9086 | 7.6609 | 6.3772 | 4.0953 | 1.201× win | 1.871× win | 0.142× loss | 0.222× loss |
| peak/2037883 | 7.1264 | 1.7336 | 74.5979 | 44.3621 | 21.3299 | 1.682× win | 3.497× win | 0.039× loss | 0.081× loss |
| peak/3961121 | 7.0502 | 1.7807 | 74.6566 | 44.5320 | 21.3984 | 1.676× win | 3.489× win | 0.040× loss | 0.083× loss |

## CPython 3.15.3

### Complete streams

| Method | Reference | Wins / ties / losses | GM | Worst | Ref sum ms | Method sum ms | Ratio of sums |
|---|---|---:|---:|---|---:|---:|---:|
| Snapshots | Faster of Full, MemoFull | 2 / 0 / 12 | 0.116× | 0.023× peak/3961121 | 129.9563 | 1605.5452 | 0.081× |
| PythonSnapshots | Snapshots | 14 / 0 / 0 | 3.620× | 1.687× peak/2037883 | 1605.5452 | 281.6620 | 5.700× |
| PythonSnapshots | Faster of Full, MemoFull | 4 / 0 / 10 | 0.422× | 0.039× peak/3961121 | 129.9563 | 281.6620 | 0.461× |
| NativeSnapshots | Snapshots | 14 / 0 / 0 | 8.160× | 2.247× receipts/3961121 | 1605.5452 | 126.7324 | 12.669× |
| NativeSnapshots | Faster of Full, MemoFull | 8 / 0 / 6 | 0.950× | 0.070× peak/3961121 | 129.9563 | 126.7324 | 1.025× |
| Edits | Faster of Blocks, Specialist | 0 / 0 / 14 | 0.158× | 0.027× peak/2037883 | 43.8704 | 347.8413 | 0.126× |
| PythonEdits | Edits | 14 / 0 / 0 | 1.695× | 1.067× receipts/3961121 | 347.8413 | 189.9236 | 1.831× |
| PythonEdits | Faster of Blocks, Specialist | 0 / 0 / 14 | 0.267× | 0.048× peak/2037883 | 43.8704 | 189.9236 | 0.231× |
| NativeEdits | Edits | 14 / 0 / 0 | 2.625× | 1.187× receipts/3961121 | 347.8413 | 110.0089 | 3.162× |
| NativeEdits | Faster of Blocks, Specialist | 4 / 0 / 10 | 0.414× | 0.088× peak/3961121 | 43.8704 | 110.0089 | 0.399× |

### Setup through the first retained answer

| Method | Reference | Wins / ties / losses | GM | Worst | Ref sum ms | Method sum ms | Ratio of sums |
|---|---|---:|---:|---|---:|---:|---:|
| Snapshots | Faster of Full, MemoFull | 0 / 0 / 14 | 0.051× | 0.015× manifest/3961121 | 5.5922 | 71.0761 | 0.079× |
| PythonSnapshots | Snapshots | 14 / 0 / 0 | 2.036× | 1.034× receipts/2037883 | 71.0761 | 32.4332 | 2.191× |
| PythonSnapshots | Faster of Full, MemoFull | 0 / 0 / 14 | 0.103× | 0.020× manifest/3961121 | 5.5922 | 32.4332 | 0.172× |
| NativeSnapshots | Snapshots | 14 / 0 / 0 | 3.378× | 1.129× receipts/3961121 | 71.0761 | 19.1964 | 3.703× |
| NativeSnapshots | Faster of Full, MemoFull | 0 / 0 / 14 | 0.172× | 0.036× manifest/3961121 | 5.5922 | 19.1964 | 0.291× |
| Edits | Faster of Blocks, Specialist | 0 / 0 / 14 | 0.107× | 0.029× peak/3961121 | 10.6032 | 70.9407 | 0.149× |
| PythonEdits | Edits | 14 / 0 / 0 | 2.035× | 1.043× receipts/3961121 | 70.9407 | 32.3945 | 2.190× |
| PythonEdits | Faster of Blocks, Specialist | 0 / 0 / 14 | 0.218× | 0.082× peak/3961121 | 10.6032 | 32.3945 | 0.327× |
| NativeEdits | Edits | 14 / 0 / 0 | 3.361× | 1.137× receipts/3961121 | 70.9407 | 19.4361 | 3.650× |
| NativeEdits | Faster of Blocks, Specialist | 0 / 0 / 14 | 0.360× | 0.111× peak/3961121 | 10.6032 | 19.4361 | 0.546× |

### Complete snapshots

| Task / seed | Full | MemoFull | Snapshots | Python | Native | Python vs old | Native vs old | Python vs faster control | Native vs faster control |
|---|---:|---:|---:|---:|---:|---|---|---|---|
| invoice/2037883 | 12.8018 | 57.4076 | 181.2141 | 11.3915 | 3.1841 | 15.908× win | 56.912× win | 1.124× win | 4.021× win |
| invoice/3961121 | 12.4180 | 57.1842 | 179.1953 | 11.3529 | 3.0923 | 15.784× win | 57.948× win | 1.094× win | 4.016× win |
| receipts/2037883 | 73.7463 | 3.1189 | 6.0494 | 3.4129 | 2.6832 | 1.772× win | 2.255× win | 0.914× loss | 1.162× win |
| receipts/3961121 | 74.3040 | 3.0939 | 5.9789 | 3.3676 | 2.6613 | 1.775× win | 2.247× win | 0.919× loss | 1.163× win |
| balance/2037883 | 15.1927 | 219.9218 | 105.9358 | 46.4612 | 18.1134 | 2.280× win | 5.848× win | 0.327× loss | 0.839× loss |
| balance/3961121 | 15.1671 | 218.8498 | 110.3674 | 51.6342 | 21.5523 | 2.137× win | 5.121× win | 0.294× loss | 0.704× loss |
| robot/2037883 | 14.9232 | 27.5146 | 13.5269 | 5.4799 | 1.6655 | 2.468× win | 8.122× win | 2.723× win | 8.960× win |
| robot/3961121 | 15.7494 | 28.6367 | 14.2229 | 5.7680 | 1.7729 | 2.466× win | 8.022× win | 2.730× win | 8.883× win |
| monitor/2037883 | 16.4221 | 98.7409 | 411.4705 | 22.6993 | 9.0651 | 18.127× win | 45.391× win | 0.723× loss | 1.812× win |
| monitor/3961121 | 16.4555 | 97.6480 | 412.6896 | 23.0482 | 9.1424 | 17.906× win | 45.140× win | 0.714× loss | 1.800× win |
| manifest/2037883 | 0.7152 | 4.3225 | 12.6303 | 7.2029 | 4.1361 | 1.754× win | 3.054× win | 0.099× loss | 0.173× loss |
| manifest/3961121 | 0.6998 | 4.2998 | 12.2421 | 7.0328 | 4.0577 | 1.741× win | 3.017× win | 0.100× loss | 0.172× loss |
| peak/2037883 | 1.5967 | 16.7854 | 69.6479 | 41.2746 | 22.7154 | 1.687× win | 3.066× win | 0.039× loss | 0.070× loss |
| peak/3961121 | 1.6019 | 16.8492 | 70.3742 | 41.5360 | 22.8908 | 1.694× win | 3.074× win | 0.039× loss | 0.070× loss |

### Explicit splices

| Task / seed | Blocks | Specialist | Edits | Python | Native | Python vs old | Native vs old | Python vs faster control | Native vs faster control |
|---|---:|---:|---:|---:|---:|---|---|---|---|
| invoice/2037883 | 1.2735 | 0.4183 | 6.1112 | 2.7414 | 1.7600 | 2.229× win | 3.472× win | 0.153× loss | 0.238× loss |
| invoice/3961121 | 1.2825 | 0.4129 | 6.0888 | 2.7154 | 1.7431 | 2.242× win | 3.493× win | 0.152× loss | 0.237× loss |
| receipts/2037883 | 2.1724 | 1.9600 | 3.0505 | 2.8459 | 2.5642 | 1.072× win | 1.190× win | 0.689× loss | 0.764× loss |
| receipts/3961121 | 2.1335 | 1.9461 | 3.0341 | 2.8441 | 2.5557 | 1.067× win | 1.187× win | 0.684× loss | 0.761× loss |
| balance/2037883 | 12.7527 | 8.6353 | 62.7104 | 30.0246 | 15.8406 | 2.089× win | 3.959× win | 0.288× loss | 0.545× loss |
| balance/3961121 | 12.7453 | 8.6690 | 66.6368 | 34.5989 | 19.9624 | 1.926× win | 3.338× win | 0.251× loss | 0.434× loss |
| robot/2037883 | 1.5852 | 2.4407 | 4.3706 | 2.3768 | 1.5192 | 1.839× win | 2.877× win | 0.667× loss | 1.043× win |
| robot/3961121 | 1.6519 | 2.5587 | 4.5903 | 2.4773 | 1.6077 | 1.853× win | 2.855× win | 0.667× loss | 1.027× win |
| monitor/2037883 | 6.4644 | 23.5927 | 20.6650 | 9.6873 | 6.0999 | 2.133× win | 3.388× win | 0.667× loss | 1.060× win |
| monitor/3961121 | 6.5163 | 23.6406 | 20.9006 | 9.7312 | 6.0910 | 2.148× win | 3.431× win | 0.670× loss | 1.070× win |
| manifest/2037883 | 4.1546 | 0.9483 | 7.1565 | 5.7749 | 3.9081 | 1.239× win | 1.831× win | 0.164× loss | 0.243× loss |
| manifest/3961121 | 3.9530 | 0.9243 | 6.9916 | 5.7784 | 3.8108 | 1.210× win | 1.835× win | 0.160× loss | 0.243× loss |
| peak/2037883 | 7.6988 | 1.8609 | 67.6826 | 39.1216 | 21.1683 | 1.730× win | 3.197× win | 0.048× loss | 0.088× loss |
| peak/3961121 | 7.7099 | 1.8775 | 67.8523 | 39.2059 | 21.3781 | 1.731× win | 3.174× win | 0.048× loss | 0.088× loss |

## Work across complete streams

Cells show projections / merges. Python and native candidate counts agree on both builds. Full items gives the sum of all snapshot lengths. These counts exclude validation and allocation costs.

| Task / seed | Answers | Full items | Old snapshots | New snapshots | Old splices | New splices |
|---|---:|---:|---:|---:|---:|---:|
| invoice/2037883 | 65 | 532,705 | 39,175 / 47,678 | 8,303 / 12,139 | 8,303 / 12,144 | 8,303 / 12,144 |
| invoice/3961121 | 65 | 532,705 | 40,764 / 50,657 | 8,303 / 12,106 | 8,303 / 12,106 | 8,303 / 12,106 |
| receipts/2037883 | 43 | 29,009 | 743 / 4,305 | 743 / 2,386 | 743 / 2,386 | 743 / 2,386 |
| receipts/3961121 | 43 | 29,009 | 743 / 4,275 | 743 / 2,343 | 743 / 2,371 | 743 / 2,371 |
| balance/2037883 | 63 | 1,032,192 | 58,546 / 61,664 | 58,546 / 61,664 | 58,546 / 61,664 | 58,546 / 61,664 |
| balance/3961121 | 63 | 1,032,192 | 57,607 / 61,679 | 57,607 / 61,679 | 57,607 / 61,679 | 57,607 / 61,679 |
| robot/2037883 | 53 | 216,128 | 256 / 6,048 | 256 / 6,048 | 256 / 6,048 | 256 / 6,048 |
| robot/3961121 | 53 | 217,711 | 256 / 6,142 | 256 / 6,142 | 256 / 6,142 | 256 / 6,142 |
| monitor/2037883 | 61 | 737,280 | 2 / 466,499 | 2 / 28,747 | 2 / 28,434 | 2 / 28,434 |
| monitor/3961121 | 61 | 737,280 | 2 / 467,331 | 2 / 28,965 | 2 / 28,644 | 2 / 28,644 |
| manifest/2037883 | 47 | 70,676 | 6,278 / 9,145 | 6,278 / 9,036 | 6,278 / 9,145 | 6,278 / 9,036 |
| manifest/3961121 | 47 | 70,676 | 6,279 / 9,117 | 6,279 / 9,069 | 6,279 / 9,117 | 6,279 / 9,069 |
| peak/2037883 | 33 | 196,608 | 155,125 / 155,449 | 155,125 / 155,449 | 155,125 / 155,449 | 155,125 / 155,449 |
| peak/3961121 | 33 | 196,608 | 155,126 / 155,479 | 155,126 / 155,479 | 155,126 / 155,479 | 155,126 / 155,479 |

The generators were known. New seeds vary the records within these designs. The results apply to the tested workloads and machine. A caller who only has snapshots would need to discover edits before using the splice interface.
