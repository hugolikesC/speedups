# Traced allocations of checked native query engines

CPython 3.13.18 on Darwin arm64 with 64-bit pointers. The full matrix has 5 observations per method and case.

Record SHA-256 is a6b6d4d764d01ce4aa2828461cf3913a42df278a07f29401e702f485f8670d32.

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
| sparse | first | 193,600 (193,600–193,600) | 165,016 (165,016–165,016) | 7,209,472 (7,209,472–7,209,472) | 4,463,336 (4,463,336–4,463,336) | 10,625,688 (10,625,688–10,625,688) |
| sparse | constructed | 131,232 | 131,384 | 131,208 | 131,440 | 131,360 |
| sparse | warm | 193,600 | 165,016 | 7,209,472 | 4,463,336 | 10,625,688 |
| sparse | edit only | 193,600 | 173,208 | 7,209,472 | 4,463,336 | 10,625,688 |
| sparse | refreshed | 193,600 | 173,208 | 7,209,472 | 4,463,336 | 10,625,688 |
| sparse | cleared | 131,608 | 131,760 | 131,584 | 131,816 | 131,736 |
| sparse | released | 360 | 360 | 360 | 360 | 360 |
| sparse | after gc | 0 | 0 | 0 | 0 | 0 |
| sparse | peak through first | 193,952 | 165,400 | 7,209,856 | 4,463,720 | 10,626,072 |
| sparse | peak through after gc | 193,952 | 173,552 | 7,209,856 | 4,463,720 | 10,626,072 |
| partial | first | 1,392,672 (1,392,672–1,392,672) | 1,650,808 (1,650,808–1,650,808) | 7,209,472 (7,209,472–7,209,472) | 4,463,336 (4,463,336–4,463,336) | 10,625,688 (10,625,688–10,625,688) |
| partial | constructed | 131,232 | 131,384 | 131,208 | 131,440 | 131,360 |
| partial | warm | 1,392,672 | 1,650,808 | 7,209,472 | 4,463,336 | 10,625,688 |
| partial | edit only | 1,392,672 | 1,659,000 | 7,209,472 | 4,463,336 | 10,625,688 |
| partial | refreshed | 1,392,672 | 1,659,000 | 7,209,472 | 4,463,336 | 10,625,688 |
| partial | cleared | 131,608 | 131,760 | 131,584 | 131,816 | 131,736 |
| partial | released | 360 | 360 | 360 | 360 | 360 |
| partial | after gc | 0 | 0 | 0 | 0 | 0 |
| partial | peak through first | 1,425,480 | 1,683,616 | 7,242,280 | 4,496,144 | 10,658,496 |
| partial | peak through after gc | 1,425,480 | 1,691,808 | 7,242,280 | 4,496,144 | 10,658,496 |
| dense | first | 6,709,880 (6,709,880–6,709,880) | 10,634,000 (10,634,000–10,634,000) | 7,209,472 (7,209,472–7,209,472) | 4,463,336 (4,463,336–4,463,336) | 10,625,688 (10,625,688–10,625,688) |
| dense | constructed | 131,232 | 131,384 | 131,208 | 131,440 | 131,360 |
| dense | warm | 6,709,880 | 10,634,000 | 7,209,472 | 4,463,336 | 10,625,688 |
| dense | edit only | 6,709,880 | 10,642,192 | 7,209,472 | 4,463,336 | 10,625,688 |
| dense | refreshed | 6,709,880 | 10,642,192 | 7,209,472 | 4,463,336 | 10,625,688 |
| dense | cleared | 131,608 | 131,760 | 131,584 | 131,816 | 131,736 |
| dense | released | 360 | 360 | 360 | 360 | 360 |
| dense | after gc | 0 | 0 | 0 | 0 | 0 |
| dense | peak through first | 6,972,064 | 10,896,184 | 7,471,656 | 4,725,520 | 10,887,872 |
| dense | peak through after gc | 6,972,064 | 10,904,376 | 7,471,656 | 4,725,520 | 10,887,872 |
| kits | first | 2,587,808 (2,587,808–2,587,808) | 1,027,064 (1,027,064–1,027,064) | 8,913,280 (8,913,280–8,913,280) | 5,186,424 (5,186,424–5,186,424) | 10,756,632 (10,756,632–10,756,632) |
| kits | constructed | 131,232 | 131,384 | 131,208 | 131,440 | 131,360 |
| kits | warm | 2,587,808 | 1,027,064 | 8,913,280 | 5,186,424 | 10,756,632 |
| kits | edit only | 883,872 | 1,035,256 | 7,209,344 | 5,186,424 | 10,756,632 |
| kits | refreshed | 2,587,808 | 1,035,256 | 8,913,280 | 5,186,424 | 10,756,632 |
| kits | cleared | 131,480 | 131,632 | 131,456 | 131,688 | 131,608 |
| kits | released | 232 | 232 | 232 | 232 | 232 |
| kits | after gc | 0 | 0 | 0 | 0 | 0 |
| kits | peak through first | 2,653,384 | 1,092,640 | 8,978,856 | 5,252,000 | 10,822,208 |
| kits | peak through after gc | 2,653,384 | 1,100,832 | 8,978,856 | 5,252,000 | 10,822,208 |

Tracing starts after imports, input preparation and counter allocation. All engine and callback weak references expired before collection. Counts exclude untraced native allocations, stacks and allocator overhead. They cannot establish resident memory, leaks or speed.
