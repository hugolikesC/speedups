# Traced allocations of checked native query engines

CPython 3.15.3 on Darwin arm64 with 64-bit pointers. The full matrix has 5 observations per method and case.

Record SHA-256 is c985440d921323f6d63da0f4035dd5621de95ccbc068e1469962c97425826a37.

## Verified work

Each pair gives calls to compute and input reads. All methods agreed on the initial work. The refreshed columns group methods by index tracking. The unchanged and edit-only requests triggered no computations.

| Case | Possible | Inputs | Roots | Changed | First | Hybrid, E, B refresh | D, Masked refresh |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| sparse | 65,536 | 16,384 | 32 | 1 | 128 / 128 | 4 / 4 | 4 / 4 |
| partial | 65,536 | 16,384 | 2,048 | 2 | 8,192 / 8,192 | 5 / 5 | 80 / 80 |
| dense | 65,536 | 16,384 | 16,384 | 4 | 65,536 / 65,536 | 10 / 10 | 160 / 160 |
| kits | 65,536 | 16,384 | 4,096 | 4,096 | 4,097 / 61,441 | 4,097 / 61,441 | 4,097 / 61,441 |

## Allocation checkpoints in bytes

The first row for each case shows the median and observed range after dropping the first reply. Other rows show medians. Peaks are cumulative and include replies, transient work and sampling. The kits case computes new integers and changes a shared fee. The three chain cases reuse input integers.

| Case | Checkpoint | Hybrid | D | E | B | Masked |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| sparse | first | 194,072 (194,072–194,072) | 165,488 (165,488–165,488) | 7,209,944 (7,209,944–7,209,944) | 4,463,808 (4,463,808–4,463,808) | 10,626,160 (10,626,160–10,626,160) |
| sparse | constructed | 131,232 | 131,384 | 131,208 | 131,440 | 131,360 |
| sparse | warm | 194,072 | 165,488 | 7,209,944 | 4,463,808 | 10,626,160 |
| sparse | edit only | 194,072 | 173,680 | 7,209,944 | 4,463,808 | 10,626,160 |
| sparse | refreshed | 194,072 | 173,680 | 7,209,944 | 4,463,808 | 10,626,160 |
| sparse | cleared | 132,080 | 132,232 | 132,056 | 132,288 | 132,208 |
| sparse | released | 840 | 840 | 840 | 840 | 840 |
| sparse | after gc | 0 | 0 | 0 | 0 | 0 |
| sparse | peak through first | 194,376 | 165,792 | 7,210,248 | 4,464,112 | 10,626,464 |
| sparse | peak through after gc | 194,376 | 173,984 | 7,210,248 | 4,464,112 | 10,626,464 |
| partial | first | 1,393,144 (1,393,144–1,393,144) | 1,651,280 (1,651,280–1,651,280) | 7,209,944 (7,209,944–7,209,944) | 4,463,808 (4,463,808–4,463,808) | 10,626,160 (10,626,160–10,626,160) |
| partial | constructed | 131,232 | 131,384 | 131,208 | 131,440 | 131,360 |
| partial | warm | 1,393,144 | 1,651,280 | 7,209,944 | 4,463,808 | 10,626,160 |
| partial | edit only | 1,393,144 | 1,659,472 | 7,209,944 | 4,463,808 | 10,626,160 |
| partial | refreshed | 1,393,144 | 1,659,472 | 7,209,944 | 4,463,808 | 10,626,160 |
| partial | cleared | 132,080 | 132,232 | 132,056 | 132,288 | 132,208 |
| partial | released | 840 | 840 | 840 | 840 | 840 |
| partial | after gc | 0 | 0 | 0 | 0 | 0 |
| partial | peak through first | 1,425,960 | 1,684,096 | 7,242,760 | 4,496,624 | 10,658,976 |
| partial | peak through after gc | 1,425,960 | 1,692,288 | 7,242,760 | 4,496,624 | 10,658,976 |
| dense | first | 6,710,352 (6,710,352–6,710,352) | 10,634,472 (10,634,472–10,634,472) | 7,209,944 (7,209,944–7,209,944) | 4,463,808 (4,463,808–4,463,808) | 10,626,160 (10,626,160–10,626,160) |
| dense | constructed | 131,232 | 131,384 | 131,208 | 131,440 | 131,360 |
| dense | warm | 6,710,352 | 10,634,472 | 7,209,944 | 4,463,808 | 10,626,160 |
| dense | edit only | 6,710,352 | 10,642,664 | 7,209,944 | 4,463,808 | 10,626,160 |
| dense | refreshed | 6,710,352 | 10,642,664 | 7,209,944 | 4,463,808 | 10,626,160 |
| dense | cleared | 132,080 | 132,232 | 132,056 | 132,288 | 132,208 |
| dense | released | 840 | 840 | 840 | 840 | 840 |
| dense | after gc | 0 | 0 | 0 | 0 | 0 |
| dense | peak through first | 6,972,544 | 10,896,664 | 7,472,136 | 4,726,000 | 10,888,352 |
| dense | peak through after gc | 6,972,544 | 10,904,856 | 7,472,136 | 4,726,000 | 10,888,352 |
| kits | first | 2,588,096 (2,588,096–2,588,096) | 1,027,352 (1,027,352–1,027,352) | 8,913,568 (8,913,568–8,913,568) | 5,186,712 (5,186,712–5,186,712) | 10,756,920 (10,756,920–10,756,920) |
| kits | constructed | 131,232 | 131,384 | 131,208 | 131,440 | 131,360 |
| kits | warm | 2,588,096 | 1,027,352 | 8,913,568 | 5,186,712 | 10,756,920 |
| kits | edit only | 887,232 | 1,035,544 | 7,212,704 | 5,186,712 | 10,756,920 |
| kits | refreshed | 2,588,096 | 1,035,576 | 8,913,568 | 5,186,744 | 10,756,952 |
| kits | cleared | 134,840 | 134,992 | 134,816 | 135,048 | 134,968 |
| kits | released | 3,600 | 3,600 | 3,600 | 3,600 | 3,600 |
| kits | after gc | 0 | 0 | 0 | 0 | 0 |
| kits | peak through first | 2,653,680 | 1,092,936 | 8,979,152 | 5,252,296 | 10,822,504 |
| kits | peak through after gc | 2,653,680 | 1,101,160 | 8,979,152 | 5,252,328 | 10,822,536 |

Tracing starts after imports, input preparation and counter allocation. All engine and callback weak references expired before collection. Counts exclude untraced native allocations, stacks and allocator overhead. They cannot establish resident memory, leaks or speed.
