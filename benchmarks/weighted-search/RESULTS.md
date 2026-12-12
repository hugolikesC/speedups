# How much of the source tree gets read?

[Plan](PROTOCOL.md) · [Queries](plan.json) · [Stored matches](fixture.json)

338 files, 32 literal queries, 6 misses. Each file costs its full length, including a file containing a hit. The reported expectations integrate over every outcome. The work model excludes planning, sampling and file access overhead.

Over all possible singleton matches, the optimal deterministic factor is 6.380185 (139675/21892). The optimal expected factor is 5.893004 (68718544835/11661037266). The witness has 134 blocks. The exact lottery uses 253 permutations.

## Totals over the 32 queries

| Strategy | Bytes | Natural / strategy | Strategy / best per query |
|---|---:|---:|---:|
| natural | 23,443,775.0 | 1.0000 | 1.3890 |
| small_first | 21,325,276.0 | 1.0993 | 1.2635 |
| large_first | 26,959,031.0 | 0.8696 | 1.5973 |
| implementation_first | 26,587,020.0 | 0.8818 | 1.5753 |
| checks_first | 28,569,559.0 | 0.8206 | 1.6927 |
| documentation_first | 28,846,974.0 | 0.8127 | 1.7092 |
| measurement_first | 23,505,648.0 | 0.9974 | 1.3927 |
| component_round_robin | 23,960,134.0 | 0.9784 | 1.4196 |
| Uniform draw | 25,399,677.1 | 0.9230 | 1.5049 |
| Deadline order | 24,500,089.0 | 0.9569 | 1.4516 |
| Minimax lottery | 24,306,071.1 | 0.9645 | 1.4401 |
| Best per query | 16,877,801.0 | 1.3890 | 1.0000 |

## Work by family

Best single picks one supplied order after seeing the entire family. Best per query can pick a different supplied order each time.

| Family | Queries | Misses | Natural | Best single | Best per query | Uniform | Deadline | Lottery |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| algorithms | 8 | 0 | 2,410,827 | 1,049,570 | 554,808 | 2,954,351.1 | 3,198,652 | 3,187,478.6 |
| runtime | 6 | 0 | 2,649,447 | 510,826 | 240,457 | 1,904,480.8 | 1,289,076 | 1,334,391.5 |
| tests_and_dependencies | 6 | 3 | 8,465,291 | 7,686,943 | 7,615,634 | 8,636,463.0 | 7,974,560 | 7,989,856.6 |
| documentation | 6 | 1 | 3,362,168 | 2,759,526 | 2,742,704 | 3,865,958.4 | 3,865,674 | 3,820,878.0 |
| native_shift | 6 | 2 | 6,556,042 | 6,556,042 | 5,724,198 | 8,038,423.9 | 8,172,127 | 7,973,466.4 |

## Individual queries

Every column measures bytes. Uniform and lottery display expected bytes rounded to the nearest tenth. Best uses a different supplied order for each query.

| Query | Hits | Natural | Best | Uniform | Deadline | Lottery |
|---|---:|---:|---:|---:|---:|---:|
| binary_search | 12 | 209,429 | 22,151 | 307,611.8 | 87,886 | 117,368.5 |
| heap_push | 12 | 559,160 | 107,642 | 512,746.2 | 641,979 | 634,334.8 |
| default_dictionary | 9 | 209,429 | 22,151 | 381,893.9 | 87,886 | 113,511.8 |
| population_count | 20 | 151,501 | 22,151 | 222,959.2 | 87,886 | 89,300.4 |
| bounded_cache | 5 | 258,348 | 92,029 | 483,274.6 | 558,907 | 542,327.3 |
| generator_delegation | 16 | 325,455 | 119,576 | 382,304.6 | 715,851 | 704,661.9 |
| buffer_view | 19 | 439,157 | 110,228 | 368,685.9 | 678,088 | 649,574.1 |
| integer_bytes | 15 | 258,348 | 58,880 | 294,874.9 | 340,169 | 336,399.8 |
| async_functions | 34 | 464,211 | 11,306 | 139,751.8 | 48,602 | 48,438.1 |
| thread_executor | 4 | 912,531 | 11,306 | 751,502.1 | 48,602 | 66,626.3 |
| temporary_directory | 19 | 109,915 | 27,925 | 68,088.0 | 104,659 | 125,658.6 |
| json_parser | 29 | 5,050 | 5,050 | 40,877.1 | 16,813 | 18,587.7 |
| heap_trace | 5 | 413,656 | 55,555 | 429,718.8 | 316,761 | 319,441.1 |
| timing | 18 | 744,084 | 129,315 | 474,543.0 | 753,639 | 755,639.6 |
| exception_assertion | 38 | 566,423 | 21,334 | 469,075.2 | 74,914 | 86,244.7 |
| parameterized_test | 0 | 2,509,154 | 2,509,154 | 2,509,154.0 | 2,509,154 | 2,509,154.0 |
| numpy_alias | 4 | 16,859 | 16,859 | 416,478.1 | 65,496 | 98,561.4 |
| pandas_alias | 0 | 2,509,154 | 2,509,154 | 2,509,154.0 | 2,509,154 | 2,509,154.0 |
| tensorflow_alias | 0 | 2,509,154 | 2,509,154 | 2,509,154.0 | 2,509,154 | 2,509,154.0 |
| local_rng | 30 | 354,547 | 49,979 | 223,447.6 | 306,688 | 277,588.5 |
| limitations_heading | 0 | 2,509,154 | 2,509,154 | 2,509,154.0 | 2,509,154 | 2,509,154.0 |
| linearithmic | 5 | 180,513 | 37,229 | 453,212.8 | 224,178 | 205,757.4 |
| warmup_word | 7 | 192,137 | 41,364 | 341,214.8 | 248,960 | 229,606.3 |
| nonempty_word | 43 | 11,103 | 11,103 | 107,391.5 | 47,223 | 48,664.8 |
| bytecode_disabled | 70 | 5,050 | 5,050 | 35,136.2 | 16,813 | 17,333.9 |
| elapsed_time_word | 4 | 464,211 | 138,804 | 419,849.1 | 819,346 | 810,361.6 |
| fixed_width_header | 6 | 85,837 | 8,166 | 565,292.2 | 27,069 | 31,173.3 |
| unsigned_64 | 7 | 113,963 | 43,697 | 559,311.8 | 258,524 | 247,765.5 |
| copy_bytes | 5 | 113,963 | 113,963 | 594,405.6 | 685,811 | 671,584.5 |
| cpp_vector | 1 | 1,223,971 | 540,064 | 1,301,106.2 | 2,182,415 | 2,004,635.2 |
| openmp | 0 | 2,509,154 | 2,509,154 | 2,509,154.0 | 2,509,154 | 2,509,154.0 |
| cuda_header | 0 | 2,509,154 | 2,509,154 | 2,509,154.0 | 2,509,154 | 2,509,154.0 |

## Cost relative to best supplied order on that query

Lower is better. An order outside the original eight can beat all eight.

| Query | Natural | Uniform | Deadline | Lottery |
|---|---:|---:|---:|---:|
| binary_search | 9.4546 | 13.8870 | 3.9676 | 5.2986 |
| heap_push | 5.1946 | 4.7634 | 5.9640 | 5.8930 |
| default_dictionary | 9.4546 | 17.2405 | 3.9676 | 5.1245 |
| population_count | 6.8395 | 10.0654 | 3.9676 | 4.0314 |
| bounded_cache | 2.8072 | 5.2513 | 6.0732 | 5.8930 |
| generator_delegation | 2.7217 | 3.1972 | 5.9866 | 5.8930 |
| buffer_view | 3.9841 | 3.3448 | 6.1517 | 5.8930 |
| integer_bytes | 4.3877 | 5.0081 | 5.7773 | 5.7133 |
| async_functions | 41.0588 | 12.3608 | 4.2988 | 4.2843 |
| thread_executor | 80.7121 | 66.4693 | 4.2988 | 5.8930 |
| temporary_directory | 3.9361 | 2.4382 | 3.7479 | 4.4999 |
| json_parser | 1.0000 | 8.0945 | 3.3293 | 3.6807 |
| heap_trace | 7.4459 | 7.7350 | 5.7018 | 5.7500 |
| timing | 5.7540 | 3.6697 | 5.8279 | 5.8434 |
| exception_assertion | 26.5502 | 21.9872 | 3.5115 | 4.0426 |
| parameterized_test | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| numpy_alias | 1.0000 | 24.7036 | 3.8849 | 5.8462 |
| pandas_alias | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| tensorflow_alias | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| local_rng | 7.0939 | 4.4708 | 6.1363 | 5.5541 |
| limitations_heading | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| linearithmic | 4.8487 | 12.1736 | 6.0216 | 5.5268 |
| warmup_word | 4.6450 | 8.2491 | 6.0188 | 5.5509 |
| nonempty_word | 1.0000 | 9.6723 | 4.2532 | 4.3830 |
| bytecode_disabled | 1.0000 | 6.9577 | 3.3293 | 3.4325 |
| elapsed_time_word | 3.3444 | 3.0248 | 5.9029 | 5.8382 |
| fixed_width_header | 10.5115 | 69.2251 | 3.3148 | 3.8174 |
| unsigned_64 | 2.6080 | 12.7998 | 5.9163 | 5.6701 |
| copy_bytes | 1.0000 | 5.2158 | 6.0178 | 5.8930 |
| cpp_vector | 2.2663 | 2.4092 | 4.0410 | 3.7118 |
| openmp | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| cuda_header | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
