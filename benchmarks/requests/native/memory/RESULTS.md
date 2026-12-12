# Traced memory for checked queries

Separate live allocation traces in bytes for [8,192 possible questions](README.md). The sparse request reaches 128 questions. The dense one reaches all 8,192. Borrowed answers point to prebuilt integers. Computed answers create new integers. Live is measured after dropping the first reply, and Clear after one edit, a refresh and cache reset. Peak covers construction through object release. The [speed comparison](../RESULTS.md) uses different inputs. These are snapshots of tracked allocations, excluding prebuilt inputs, native library mappings, interpreter startup and process RSS.

The native masked engine allocates storage for the whole question range on the first nonempty request. This is especially visible on sparse requests with many inputs. Clearing it frees the table. Native direct keeps its smaller arrays. The Python engine's retained bytes depend on the number of questions it used. See the [probe](probe.py) and [block checks](check.py) for attribution limits.

## CPython [3.13.18](py313.json)

| Inputs | Roots | Payload | Method | Created | Live | Clear | Peak | Released |
|---:|---:|---|---|---:|---:|---:|---:|---:|
| 64 | 32 | borrowed | python | 208,737 | 213,241 | 1,776 | 215,281 | 1,224 |
| 64 | 32 | borrowed | direct | 140,048 | 140,104 | 140,104 | 140,512 | 112 |
| 64 | 32 | borrowed | masked | 856 | 329,112 | 920 | 329,520 | 56 |
| 64 | 32 | computed | python | 208,737 | 217,337 | 1,776 | 219,249 | 1,224 |
| 64 | 32 | computed | direct | 140,048 | 144,200 | 140,104 | 144,560 | 112 |
| 64 | 32 | computed | masked | 856 | 333,208 | 920 | 333,568 | 56 |
| 64 | 2048 | borrowed | python | 208,737 | 467,237 | 1,776 | 502,813 | 1,224 |
| 64 | 2048 | borrowed | direct | 140,048 | 140,104 | 140,104 | 172,912 | 112 |
| 64 | 2048 | borrowed | masked | 856 | 329,112 | 920 | 361,920 | 56 |
| 64 | 2048 | computed | python | 208,737 | 729,381 | 1,776 | 764,957 | 1,224 |
| 64 | 2048 | computed | direct | 140,048 | 402,248 | 140,104 | 435,056 | 112 |
| 64 | 2048 | computed | masked | 856 | 591,256 | 920 | 624,064 | 56 |
| 256 | 32 | borrowed | python | 221,745 | 228,097 | 3,312 | 230,137 | 1,224 |
| 256 | 32 | borrowed | direct | 141,584 | 141,640 | 141,640 | 142,000 | 112 |
| 256 | 32 | borrowed | masked | 2,392 | 528,792 | 2,456 | 529,152 | 56 |
| 256 | 32 | computed | python | 221,745 | 232,193 | 3,312 | 234,105 | 1,224 |
| 256 | 32 | computed | direct | 141,584 | 145,736 | 141,640 | 146,096 | 112 |
| 256 | 32 | computed | masked | 2,392 | 532,888 | 2,456 | 533,248 | 56 |
| 256 | 2048 | borrowed | python | 221,745 | 599,693 | 3,312 | 635,269 | 1,224 |
| 256 | 2048 | borrowed | direct | 141,584 | 141,640 | 141,640 | 174,448 | 112 |
| 256 | 2048 | borrowed | masked | 2,392 | 528,792 | 2,456 | 561,600 | 56 |
| 256 | 2048 | computed | python | 221,745 | 861,837 | 3,312 | 897,413 | 1,224 |
| 256 | 2048 | computed | direct | 141,584 | 403,784 | 141,640 | 436,592 | 112 |
| 256 | 2048 | computed | masked | 2,392 | 790,936 | 2,456 | 823,744 | 56 |
| 1024 | 32 | borrowed | python | 323,037 | 335,509 | 9,456 | 337,549 | 1,224 |
| 1024 | 32 | borrowed | direct | 147,728 | 147,784 | 147,784 | 148,144 | 112 |
| 1024 | 32 | borrowed | masked | 8,536 | 1,327,512 | 8,600 | 1,327,872 | 56 |
| 1024 | 32 | computed | python | 323,037 | 339,605 | 9,456 | 341,517 | 1,224 |
| 1024 | 32 | computed | direct | 147,728 | 151,880 | 147,784 | 152,240 | 112 |
| 1024 | 32 | computed | masked | 8,536 | 1,331,608 | 8,600 | 1,331,968 | 56 |
| 1024 | 2048 | borrowed | python | 323,037 | 1,122,593 | 9,456 | 1,158,169 | 1,224 |
| 1024 | 2048 | borrowed | direct | 147,728 | 147,784 | 147,784 | 180,592 | 112 |
| 1024 | 2048 | borrowed | masked | 8,536 | 1,327,512 | 8,600 | 1,360,320 | 56 |
| 1024 | 2048 | computed | python | 323,037 | 1,384,737 | 9,456 | 1,420,313 | 1,224 |
| 1024 | 2048 | computed | direct | 147,728 | 409,928 | 147,784 | 442,736 | 112 |
| 1024 | 2048 | computed | masked | 8,536 | 1,589,656 | 8,600 | 1,622,464 | 56 |
| 4096 | 32 | borrowed | python | 672,429 | 684,901 | 34,032 | 705,861 | 1,224 |
| 4096 | 32 | borrowed | direct | 172,304 | 172,360 | 172,360 | 172,720 | 112 |
| 4096 | 32 | borrowed | masked | 33,112 | 1,352,088 | 33,176 | 1,352,448 | 56 |
| 4096 | 32 | computed | python | 672,429 | 688,997 | 34,032 | 705,861 | 1,224 |
| 4096 | 32 | computed | direct | 172,304 | 176,456 | 172,360 | 176,816 | 112 |
| 4096 | 32 | computed | masked | 33,112 | 1,356,184 | 33,176 | 1,356,544 | 56 |
| 4096 | 2048 | borrowed | python | 672,429 | 1,471,985 | 34,032 | 1,507,561 | 1,224 |
| 4096 | 2048 | borrowed | direct | 172,304 | 172,360 | 172,360 | 205,168 | 112 |
| 4096 | 2048 | borrowed | masked | 33,112 | 1,352,088 | 33,176 | 1,384,896 | 56 |
| 4096 | 2048 | computed | python | 672,429 | 1,734,129 | 34,032 | 1,769,705 | 1,224 |
| 4096 | 2048 | computed | direct | 172,304 | 434,504 | 172,360 | 467,312 | 112 |
| 4096 | 2048 | computed | masked | 33,112 | 1,614,232 | 33,176 | 1,647,040 | 56 |

## CPython [3.15.3](py315.json)

| Inputs | Roots | Payload | Method | Created | Live | Clear | Peak | Released |
|---:|---:|---|---|---:|---:|---:|---:|---:|
| 64 | 32 | borrowed | python | 208,801 | 214,217 | 3,968 | 215,777 | 3,416 |
| 64 | 32 | borrowed | direct | 140,104 | 140,456 | 140,456 | 140,760 | 464 |
| 64 | 32 | borrowed | masked | 912 | 329,456 | 1,264 | 329,760 | 400 |
| 64 | 32 | computed | python | 208,753 | 218,137 | 5,648 | 219,697 | 5,096 |
| 64 | 32 | computed | direct | 140,056 | 144,376 | 143,320 | 144,680 | 3,328 |
| 64 | 32 | computed | masked | 864 | 333,376 | 4,128 | 333,680 | 3,264 |
| 64 | 2048 | borrowed | python | 208,753 | 466,117 | 5,648 | 501,757 | 5,096 |
| 64 | 2048 | borrowed | direct | 140,056 | 140,408 | 140,408 | 173,224 | 416 |
| 64 | 2048 | borrowed | masked | 864 | 329,408 | 1,216 | 362,224 | 352 |
| 64 | 2048 | computed | python | 208,753 | 728,133 | 5,648 | 763,901 | 5,096 |
| 64 | 2048 | computed | direct | 140,056 | 402,424 | 143,320 | 435,240 | 3,328 |
| 64 | 2048 | computed | masked | 864 | 591,424 | 4,128 | 624,368 | 3,264 |
| 256 | 32 | borrowed | python | 221,761 | 229,025 | 5,040 | 230,585 | 2,952 |
| 256 | 32 | borrowed | direct | 141,592 | 141,944 | 141,944 | 142,248 | 416 |
| 256 | 32 | borrowed | masked | 2,400 | 529,088 | 2,752 | 529,392 | 352 |
| 256 | 32 | computed | python | 221,761 | 232,993 | 7,184 | 234,553 | 5,096 |
| 256 | 32 | computed | direct | 141,592 | 145,912 | 144,856 | 146,216 | 3,328 |
| 256 | 32 | computed | masked | 2,400 | 533,056 | 5,664 | 533,360 | 3,264 |
| 256 | 2048 | borrowed | python | 221,761 | 600,173 | 7,184 | 635,781 | 5,096 |
| 256 | 2048 | borrowed | direct | 141,592 | 141,944 | 141,944 | 174,760 | 416 |
| 256 | 2048 | borrowed | masked | 2,400 | 529,088 | 2,752 | 561,904 | 352 |
| 256 | 2048 | computed | python | 221,761 | 862,157 | 7,184 | 897,893 | 5,096 |
| 256 | 2048 | computed | direct | 141,592 | 403,960 | 144,856 | 436,776 | 3,328 |
| 256 | 2048 | computed | masked | 2,400 | 791,104 | 5,664 | 824,048 | 3,264 |
| 1024 | 32 | borrowed | python | 323,025 | 336,409 | 11,088 | 337,969 | 2,856 |
| 1024 | 32 | borrowed | direct | 147,736 | 148,088 | 148,088 | 148,392 | 416 |
| 1024 | 32 | borrowed | masked | 8,544 | 1,327,808 | 8,896 | 1,328,112 | 352 |
| 1024 | 32 | computed | python | 323,025 | 340,377 | 13,328 | 341,937 | 5,096 |
| 1024 | 32 | computed | direct | 147,736 | 152,056 | 151,000 | 152,360 | 3,328 |
| 1024 | 32 | computed | masked | 8,544 | 1,331,776 | 11,808 | 1,332,080 | 3,264 |
| 1024 | 2048 | borrowed | python | 323,025 | 1,123,397 | 13,104 | 1,159,005 | 4,872 |
| 1024 | 2048 | borrowed | direct | 147,736 | 148,088 | 148,088 | 180,904 | 416 |
| 1024 | 2048 | borrowed | masked | 8,544 | 1,327,808 | 8,896 | 1,360,624 | 352 |
| 1024 | 2048 | computed | python | 323,025 | 1,385,413 | 13,328 | 1,421,085 | 5,096 |
| 1024 | 2048 | computed | direct | 147,736 | 410,104 | 151,000 | 442,920 | 3,328 |
| 1024 | 2048 | computed | masked | 8,544 | 1,589,824 | 11,808 | 1,622,704 | 3,264 |
| 4096 | 32 | borrowed | python | 672,321 | 685,641 | 37,520 | 706,673 | 4,712 |
| 4096 | 32 | borrowed | direct | 172,312 | 172,664 | 172,664 | 172,968 | 416 |
| 4096 | 32 | borrowed | masked | 33,120 | 1,352,384 | 33,472 | 1,352,688 | 352 |
| 4096 | 32 | computed | python | 672,321 | 689,609 | 37,904 | 707,057 | 5,096 |
| 4096 | 32 | computed | direct | 172,312 | 176,632 | 175,576 | 176,936 | 3,328 |
| 4096 | 32 | computed | masked | 33,120 | 1,356,352 | 36,384 | 1,356,656 | 3,264 |
| 4096 | 2048 | borrowed | python | 672,321 | 1,472,629 | 37,904 | 1,508,237 | 5,096 |
| 4096 | 2048 | borrowed | direct | 172,312 | 172,664 | 172,664 | 205,480 | 416 |
| 4096 | 2048 | borrowed | masked | 33,120 | 1,352,384 | 33,472 | 1,385,200 | 352 |
| 4096 | 2048 | computed | python | 672,321 | 1,734,645 | 37,904 | 1,770,317 | 5,096 |
| 4096 | 2048 | computed | direct | 172,312 | 434,680 | 175,576 | 467,496 | 3,328 |
| 4096 | 2048 | computed | masked | 33,120 | 1,614,400 | 36,384 | 1,647,280 | 3,264 |
