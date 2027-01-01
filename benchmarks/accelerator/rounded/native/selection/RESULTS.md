# Choosing a method using the length

[Rule before timing](PLAN.md) · [Original comparison](../RESULTS.md) · [Timings](measurements)

Keep BO. The size choice missed at least one adoption condition. Choice runs BO below 2²¹ positions and CI at and above it. Every time includes one calculation on prepared numbers using a single Go scheduler processor on an Apple Silicon Mac. These times exclude startup, parsing and formatting. Each time is the mean of job medians across eleven shuffled blocks. A ratio above one favors the choice. The second pass reversed job and method order.

| Pass | Set | Positions | Control | Jobs | Control ns | Choice ns | Ratio | Wins | Ties | Losses |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | All | All | BO | 192 | 565.60 | 523.73 | 1.080× | 61 | 67 | 64 |
| 1 | All | All | CI | 192 | 625.10 | 523.73 | 1.194× | 76 | 78 | 38 |
| 1 | All | 8 | BO | 48 | 45.33 | 46.25 | 0.980× | 2 | 40 | 6 |
| 1 | All | 8 | CI | 48 | 42.83 | 46.25 | 0.926× | 1 | 42 | 5 |
| 1 | All | 200,000 | BO | 48 | 311.67 | 319.46 | 0.976× | 8 | 21 | 19 |
| 1 | All | 200,000 | CI | 48 | 732.67 | 319.46 | 2.293× | 48 | 0 | 0 |
| 1 | All | 1,000,000,000 | BO | 48 | 777.75 | 834.21 | 0.932× | 6 | 4 | 38 |
| 1 | All | 1,000,000,000 | CI | 48 | 836.83 | 834.21 | 1.003× | 18 | 17 | 13 |
| 1 | All | 1,000,000,000,000,000 | BO | 48 | 1127.67 | 895.00 | 1.260× | 45 | 2 | 1 |
| 1 | All | 1,000,000,000,000,000 | CI | 48 | 888.08 | 895.00 | 0.992× | 9 | 19 | 20 |
| 1 | forms | All | BO | 96 | 789.12 | 713.65 | 1.106× | 35 | 34 | 27 |
| 1 | forms | All | CI | 96 | 828.22 | 713.65 | 1.161× | 41 | 34 | 21 |
| 1 | forms | 8 | BO | 24 | 45.33 | 43.71 | 1.037× | 1 | 21 | 2 |
| 1 | forms | 8 | CI | 24 | 43.71 | 43.71 | 1.000× | 1 | 22 | 1 |
| 1 | forms | 200,000 | BO | 24 | 513.92 | 519.04 | 0.990× | 6 | 10 | 8 |
| 1 | forms | 200,000 | CI | 24 | 986.04 | 519.04 | 1.900× | 24 | 0 | 0 |
| 1 | forms | 1,000,000,000 | BO | 24 | 1085.04 | 1102.50 | 0.984× | 6 | 2 | 16 |
| 1 | forms | 1,000,000,000 | CI | 24 | 1102.46 | 1102.50 | 1.000× | 10 | 5 | 9 |
| 1 | forms | 1,000,000,000,000,000 | BO | 24 | 1512.21 | 1189.33 | 1.271× | 22 | 1 | 1 |
| 1 | forms | 1,000,000,000,000,000 | CI | 24 | 1180.67 | 1189.33 | 0.993× | 6 | 7 | 11 |
| 1 | mixed | All | BO | 96 | 342.08 | 333.81 | 1.025× | 26 | 33 | 37 |
| 1 | mixed | All | CI | 96 | 421.99 | 333.81 | 1.264× | 35 | 44 | 17 |
| 1 | mixed | 8 | BO | 24 | 45.33 | 48.79 | 0.929× | 1 | 19 | 4 |
| 1 | mixed | 8 | CI | 24 | 41.96 | 48.79 | 0.860× | 0 | 20 | 4 |
| 1 | mixed | 200,000 | BO | 24 | 109.42 | 119.88 | 0.913× | 2 | 11 | 11 |
| 1 | mixed | 200,000 | CI | 24 | 479.29 | 119.88 | 3.998× | 24 | 0 | 0 |
| 1 | mixed | 1,000,000,000 | BO | 24 | 470.46 | 565.92 | 0.831× | 0 | 2 | 22 |
| 1 | mixed | 1,000,000,000 | CI | 24 | 571.21 | 565.92 | 1.009× | 8 | 12 | 4 |
| 1 | mixed | 1,000,000,000,000,000 | BO | 24 | 743.12 | 600.67 | 1.237× | 23 | 1 | 0 |
| 1 | mixed | 1,000,000,000,000,000 | CI | 24 | 595.50 | 600.67 | 0.991× | 3 | 12 | 9 |
| 2 | All | All | BO | 192 | 611.44 | 555.81 | 1.100× | 68 | 73 | 51 |
| 2 | All | All | CI | 192 | 665.44 | 555.81 | 1.197× | 77 | 86 | 29 |
| 2 | All | 8 | BO | 48 | 46.25 | 45.38 | 1.019× | 3 | 44 | 1 |
| 2 | All | 8 | CI | 48 | 45.40 | 45.38 | 1.000× | 2 | 45 | 1 |
| 2 | All | 200,000 | BO | 48 | 342.96 | 345.35 | 0.993× | 12 | 27 | 9 |
| 2 | All | 200,000 | CI | 48 | 774.38 | 345.35 | 2.242× | 48 | 0 | 0 |
| 2 | All | 1,000,000,000 | BO | 48 | 836.88 | 875.06 | 0.956× | 8 | 1 | 39 |
| 2 | All | 1,000,000,000 | CI | 48 | 888.00 | 875.06 | 1.015× | 16 | 20 | 12 |
| 2 | All | 1,000,000,000,000,000 | BO | 48 | 1219.69 | 957.46 | 1.274× | 45 | 1 | 2 |
| 2 | All | 1,000,000,000,000,000 | CI | 48 | 954.00 | 957.46 | 0.996× | 11 | 21 | 16 |
| 2 | forms | All | BO | 96 | 872.54 | 769.11 | 1.134× | 38 | 36 | 22 |
| 2 | forms | All | CI | 96 | 899.79 | 769.11 | 1.170× | 40 | 44 | 12 |
| 2 | forms | 8 | BO | 24 | 47.12 | 45.38 | 1.039× | 2 | 22 | 0 |
| 2 | forms | 8 | CI | 24 | 45.42 | 45.38 | 1.001× | 1 | 23 | 0 |
| 2 | forms | 200,000 | BO | 24 | 566.08 | 571.00 | 0.991× | 6 | 13 | 5 |
| 2 | forms | 200,000 | CI | 24 | 1067.67 | 571.00 | 1.870× | 24 | 0 | 0 |
| 2 | forms | 1,000,000,000 | BO | 24 | 1199.79 | 1173.71 | 1.022× | 8 | 0 | 16 |
| 2 | forms | 1,000,000,000 | CI | 24 | 1203.12 | 1173.71 | 1.025× | 10 | 10 | 4 |
| 2 | forms | 1,000,000,000,000,000 | BO | 24 | 1677.17 | 1286.38 | 1.304× | 22 | 1 | 1 |
| 2 | forms | 1,000,000,000,000,000 | CI | 24 | 1282.96 | 1286.38 | 0.997× | 5 | 11 | 8 |
| 2 | mixed | All | BO | 96 | 350.34 | 342.51 | 1.023× | 30 | 37 | 29 |
| 2 | mixed | All | CI | 96 | 431.09 | 342.51 | 1.259× | 37 | 42 | 17 |
| 2 | mixed | 8 | BO | 24 | 45.38 | 45.38 | 1.000× | 1 | 22 | 1 |
| 2 | mixed | 8 | CI | 24 | 45.38 | 45.38 | 1.000× | 1 | 22 | 1 |
| 2 | mixed | 200,000 | BO | 24 | 119.83 | 119.71 | 1.001× | 6 | 14 | 4 |
| 2 | mixed | 200,000 | CI | 24 | 481.08 | 119.71 | 4.019× | 24 | 0 | 0 |
| 2 | mixed | 1,000,000,000 | BO | 24 | 473.96 | 576.42 | 0.822× | 0 | 1 | 23 |
| 2 | mixed | 1,000,000,000 | CI | 24 | 572.88 | 576.42 | 0.994× | 6 | 10 | 8 |
| 2 | mixed | 1,000,000,000,000,000 | BO | 24 | 762.21 | 628.54 | 1.213× | 23 | 0 | 1 |
| 2 | mixed | 1,000,000,000,000,000 | CI | 24 | 625.04 | 628.54 | 0.994× | 6 | 10 | 8 |

The two passes checked 12,672 answers. Equivalent routes on a given input may have different times because of scheduling and the cost of the branch. This experiment used forms and mixed jobs excluded from the earlier timing selection.

Run `python3 -IBS -bb audit.py verify` to reconstruct the tables. Use `python3 -IBS -bb audit.py build --binary /path/to/choice` to build a new test binary. For a new pass use `python3 -IBS -bb audit.py time --binary /path/to/choice --turn 1 --dest /path/to/fresh.jsonl` and repeat with turn two and a new output file.

Executable SHA-256 `90f1c3d858d0d49c27fa575139ce861a424afa7783805c2b8f483ad458a53cf7`.
