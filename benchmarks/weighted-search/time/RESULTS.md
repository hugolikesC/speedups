# Guarded search over resident files

Guarding path order at 11/10 charged **96.57%** of natural file bytes. Its median 32-query sweep took **97.93%** of natural wall time. In 24 paired sweeps it finished faster 24 times, tied 0 times and finished slower 0 times.

The lowest supplied-order median came from `small_first`. Across all controls the lowest median came from `joined`. All probes were known before this follow-up. Wall times describe this run on resident byte strings. The byte cap carries no latency guarantee.

Measured on CPython 3.15.3, Darwin arm64. The [plan](PLAN.md) uses 338 files at `7dcd5d357cf0e5ba598617a386a899664e44ed0a`. The timed sweeps include all six misses, UTF-8 encoding and output list creation. Lower time ratios favor the row method.

Method | Logical file bytes | Setup µs | Sweep ms | Time / natural
---|---:|---:|---:|---:
natural | 23,443,775 | — | 10.7068 | 1.0000
small_first | 21,325,276 | 8.60 | 10.1898 | 0.9517
large_first | 26,959,031 | 8.04 | 12.3922 | 1.1574
implementation_first | 26,587,020 | 8.29 | 12.2575 | 1.1448
checks_first | 28,569,559 | 8.50 | 13.3845 | 1.2501
documentation_first | 28,846,974 | 8.19 | 12.9249 | 1.2072
measurement_first | 23,505,648 | 8.38 | 10.7991 | 1.0086
component_round_robin | 23,960,134 | 8.35 | 11.0084 | 1.0282
earliest | 24,500,089 | 101.44 | 11.3686 | 1.0618
guarded | 22,639,562 | 12,565.17 | 10.4856 | 0.9793
joined | — | 78.69 | 7.4858 | 0.6992
join_now | — | — | 9.5633 | 0.8932

Setup assumes the eight ID lists are available. Regenerating them together from metadata took a separate median 2,299.60 µs. Guard setup includes the public solver's unused lottery. Natural and join-per-call reuse the original tuple. Joining creates 2,509,491 bytes once for `joined` or during every `join_now` call. Whole-file charges do not describe these packed searches.

## Individual lookups

These are separately timed calls. Counts compare guarded to natural. A ratio above 1.10 refers to individual wall-time medians, including timer overhead. Rows in the group table overlap. Tiny differences can reflect measurement noise.

Group | Probes | Bytes lower / equal / higher | Time lower / equal / higher | Time above 1.10
---|---:|---:|---:|---:
All | 32 | 3 / 6 / 23 | 5 / 0 / 27 | 6
Hits | 26 | 3 / 0 / 23 | 3 / 0 / 23 | 6
Misses | 6 | 0 / 6 / 0 | 2 / 0 / 4 | 0
Native shift | 6 | 0 / 2 / 4 | 0 / 0 / 6 | 1

0 probes charged fewer file bytes under the guard and had a higher median time. The table shows microseconds per lookup for selected methods. The last column divides guarded time by natural time. The full raw record includes all methods.

Query | Hits | Natural B | Guard B | Natural µs | Small µs | Earliest µs | Guard µs | Joined µs | Join now µs | Ratio
---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:
binary_search | 12 | 209,429 | 218,349 | 79.478 | 204.812 | 36.375 | 86.709 | 67.874 | 132.145 | 1.091
heap_push | 12 | 559,160 | 577,191 | 231.354 | 51.583 | 272.812 | 239.730 | 225.917 | 297.584 | 1.036
default_dictionary | 9 | 209,429 | 218,349 | 79.021 | 245.583 | 36.124 | 86.334 | 68.083 | 132.708 | 1.093
population_count | 20 | 151,501 | 158,177 | 57.834 | 19.750 | 36.062 | 63.500 | 53.479 | 117.458 | 1.098
bounded_cache | 5 | 258,348 | 268,647 | 111.353 | 307.792 | 260.250 | 119.562 | 95.395 | 165.083 | 1.074
generator_delegation | 16 | 325,455 | 336,360 | 238.771 | 445.521 | 520.812 | 249.250 | 204.708 | 267.396 | 1.044
buffer_view | 19 | 439,157 | 453,576 | 162.771 | 174.062 | 259.312 | 171.625 | 154.979 | 232.875 | 1.054
integer_bytes | 15 | 258,348 | 268,647 | 93.751 | 142.188 | 130.458 | 100.854 | 73.104 | 138.083 | 1.076
async_functions | 34 | 464,211 | 224,951 | 347.021 | 10.146 | 39.980 | 176.062 | 320.666 | 393.271 | 0.507
thread_executor | 4 | 912,531 | 224,951 | 292.250 | 7.333 | 20.542 | 75.749 | 224.729 | 295.979 | 0.259
temporary_directory | 19 | 109,915 | 115,274 | 31.750 | 18.938 | 35.167 | 36.458 | 25.021 | 88.895 | 1.148
json_parser | 29 | 5,050 | 5,258 | 0.417 | 15.125 | 7.917 | 1.000 | 0.605 | 63.188 | 2.398
heap_trace | 5 | 413,656 | 428,075 | 162.979 | 28.292 | 131.479 | 171.229 | 141.812 | 208.333 | 1.051
timing | 18 | 744,084 | 800,227 | 258.791 | 136.146 | 262.938 | 277.125 | 207.188 | 272.812 | 1.071
exception_assertion | 38 | 566,423 | 415,303 | 204.917 | 12.459 | 32.354 | 154.896 | 184.167 | 250.375 | 0.756
parameterized_test | 0 | 2,509,154 | 2,509,154 | 733.729 | 726.083 | 739.604 | 736.312 | 534.875 | 609.437 | 1.004
numpy_alias | 4 | 16,859 | 17,675 | 6.458 | 13.729 | 34.229 | 7.938 | 4.187 | 68.209 | 1.229
pandas_alias | 0 | 2,509,154 | 2,509,154 | 1245.375 | 1217.042 | 1223.688 | 1239.772 | 784.021 | 872.895 | 0.996
tensorflow_alias | 0 | 2,509,154 | 2,509,154 | 1352.708 | 1328.208 | 1324.083 | 1348.229 | 797.395 | 865.438 | 0.997
local_rng | 30 | 354,547 | 367,042 | 104.124 | 43.541 | 96.312 | 110.625 | 95.459 | 158.938 | 1.062
limitations_heading | 0 | 2,509,154 | 2,509,154 | 1428.021 | 1409.479 | 1413.979 | 1436.459 | 826.312 | 902.125 | 1.006
linearithmic | 5 | 180,513 | 188,777 | 105.626 | 118.521 | 139.083 | 113.105 | 92.916 | 160.271 | 1.071
warmup_word | 7 | 192,137 | 201,367 | 90.791 | 93.459 | 125.209 | 98.750 | 91.750 | 157.562 | 1.088
nonempty_word | 43 | 11,103 | 11,623 | 5.292 | 19.000 | 25.958 | 6.396 | 4.917 | 68.980 | 1.209
bytecode_disabled | 70 | 5,050 | 5,258 | 2.625 | 23.041 | 12.334 | 3.209 | 2.459 | 68.959 | 1.222
elapsed_time_word | 4 | 464,211 | 480,679 | 165.062 | 72.583 | 297.562 | 174.645 | 155.833 | 232.438 | 1.058
fixed_width_header | 6 | 85,837 | 89,991 | 36.520 | 6.396 | 14.833 | 40.334 | 20.833 | 81.521 | 1.104
unsigned_64 | 7 | 113,963 | 119,322 | 55.083 | 26.812 | 126.917 | 59.375 | 51.312 | 115.062 | 1.078
copy_bytes | 5 | 113,963 | 119,322 | 54.313 | 125.834 | 339.875 | 59.063 | 55.959 | 128.229 | 1.087
cpp_vector | 1 | 1,223,971 | 1,270,247 | 443.709 | 563.230 | 796.438 | 464.459 | 378.625 | 447.604 | 1.047
openmp | 0 | 2,509,154 | 2,509,154 | 1479.521 | 1491.229 | 1481.917 | 1491.458 | 1072.917 | 1130.417 | 1.008
cuda_header | 0 | 2,509,154 | 2,509,154 | 1098.146 | 1102.374 | 1119.438 | 1104.688 | 535.292 | 602.167 | 1.006
