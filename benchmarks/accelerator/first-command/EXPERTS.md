# A comparison with 24 tailored Python programs

[Original timing](RESULTS.md) · [Follow-up code](experts.py) · [First pass](measurements/expert-1.jsonl) · [Second pass](measurements/expert-2.jsonl)

On the same 72 jobs, the application-specific Python programs took 4.407× and 3.921× as long overall as the combined command. Each specialist knows its own formula or update pattern. It receives the input data without having to read a formula. Each program still pays for a fresh process. This comparison includes interpreter startup and file conversion.

This follow-up reuses all problems from the original comparison. It is a separate paired measurement with 1,440 new launches. It provides no additional unseen inputs. Each row compares sums of five-run job medians measured together. A ratio above one favors the combined command. Pass two reverses both orders.

| Pass | Group | Jobs | Combined ms | Specialist ms | Ratio | Wins | Ties | Losses | Low | High |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | all | 72 | 737.814 | 3251.819 | 4.407× | 72 | 0 | 0 | 3.076× | 5.445× |
| 1 | sum | 18 | 187.748 | 805.875 | 4.292× | 18 | 0 | 0 | 3.076× | 5.445× |
| 1 | ranges | 18 | 177.210 | 803.280 | 4.533× | 18 | 0 | 0 | 3.658× | 5.351× |
| 1 | step | 18 | 184.843 | 815.035 | 4.409× | 18 | 0 | 0 | 3.163× | 5.444× |
| 1 | walk | 18 | 188.013 | 827.629 | 4.402× | 18 | 0 | 0 | 3.450× | 5.232× |
| 1 | short | 24 | 246.940 | 1096.923 | 4.442× | 24 | 0 | 0 | 3.163× | 5.445× |
| 1 | middle | 24 | 241.336 | 1074.007 | 4.450× | 24 | 0 | 0 | 3.508× | 5.351× |
| 1 | large | 24 | 249.539 | 1080.890 | 4.332× | 24 | 0 | 0 | 3.076× | 5.306× |
| 2 | all | 72 | 777.866 | 3049.822 | 3.921× | 72 | 0 | 0 | 2.866× | 5.892× |
| 2 | sum | 18 | 207.942 | 755.711 | 3.634× | 18 | 0 | 0 | 2.866× | 4.768× |
| 2 | ranges | 18 | 189.324 | 768.479 | 4.059× | 18 | 0 | 0 | 3.011× | 5.892× |
| 2 | step | 18 | 180.420 | 751.385 | 4.165× | 18 | 0 | 0 | 3.028× | 4.977× |
| 2 | walk | 18 | 200.181 | 774.247 | 3.868× | 18 | 0 | 0 | 2.910× | 4.913× |
| 2 | short | 24 | 248.331 | 998.910 | 4.022× | 24 | 0 | 0 | 2.910× | 4.977× |
| 2 | middle | 24 | 264.298 | 1009.837 | 3.821× | 24 | 0 | 0 | 3.011× | 4.516× |
| 2 | large | 24 | 265.237 | 1041.075 | 3.925× | 24 | 0 | 0 | 2.866× | 5.892× |

## Medians by job in milliseconds

| Family | Control | Scale | C first | X first | C second | X second |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| sum | [D](specialists/q13/D/README.md) | short | 11.643 | 46.321 | 11.976 | 44.220 |
| sum | [G](specialists/q13/G/README.md) | short | 9.547 | 51.982 | 14.609 | 45.968 |
| sum | [R](specialists/q13/R/README.md) | short | 9.392 | 41.615 | 8.847 | 42.180 |
| sum | [V](specialists/q13/V/README.md) | short | 10.195 | 44.142 | 9.725 | 39.543 |
| sum | [AA](specialists/q13/AA/README.md) | short | 8.679 | 40.439 | 10.337 | 38.643 |
| sum | [AE](specialists/q13/AE/README.md) | short | 14.565 | 49.580 | 11.812 | 38.801 |
| ranges | [D](specialists/q14/D/README.md) | short | 9.202 | 44.052 | 11.129 | 42.211 |
| ranges | [G](specialists/q14/G/README.md) | short | 9.539 | 41.409 | 8.378 | 39.881 |
| ranges | [R](specialists/q14/R/README.md) | short | 8.979 | 47.717 | 10.295 | 40.007 |
| ranges | [V](specialists/q14/V/README.md) | short | 10.044 | 42.703 | 10.107 | 43.166 |
| ranges | [AA](specialists/q14/AA/README.md) | short | 12.894 | 47.163 | 9.544 | 38.528 |
| ranges | [AE](specialists/q14/AE/README.md) | short | 10.401 | 45.346 | 10.866 | 42.974 |
| step | [D](specialists/q15/D/README.md) | short | 9.837 | 46.166 | 10.008 | 42.377 |
| step | [G](specialists/q15/G/README.md) | short | 9.335 | 48.594 | 9.577 | 41.494 |
| step | [R](specialists/q15/R/README.md) | short | 9.282 | 42.606 | 8.047 | 40.053 |
| step | [V](specialists/q15/V/README.md) | short | 14.841 | 46.948 | 10.659 | 43.301 |
| step | [AA](specialists/q15/AA/README.md) | short | 9.435 | 43.104 | 13.293 | 42.164 |
| step | [AE](specialists/q15/AE/README.md) | short | 8.904 | 48.476 | 8.563 | 41.933 |
| walk | [D](specialists/q16/D/README.md) | short | 9.860 | 51.586 | 9.956 | 40.531 |
| walk | [G](specialists/q16/G/README.md) | short | 9.350 | 42.401 | 9.823 | 46.833 |
| walk | [R](specialists/q16/R/README.md) | short | 11.762 | 44.855 | 8.908 | 40.135 |
| walk | [V](specialists/q16/V/README.md) | short | 10.649 | 49.521 | 8.562 | 38.804 |
| walk | [AA](specialists/q16/AA/README.md) | short | 10.116 | 47.804 | 14.658 | 42.660 |
| walk | [AE](specialists/q16/AE/README.md) | short | 8.487 | 42.392 | 8.651 | 42.504 |
| sum | [D](specialists/q13/D/README.md) | middle | 9.156 | 41.339 | 11.768 | 44.097 |
| sum | [G](specialists/q13/G/README.md) | middle | 10.021 | 41.584 | 11.085 | 42.290 |
| sum | [R](specialists/q13/R/README.md) | middle | 10.135 | 49.499 | 13.371 | 41.125 |
| sum | [V](specialists/q13/V/README.md) | middle | 8.650 | 42.191 | 10.852 | 42.770 |
| sum | [AA](specialists/q13/AA/README.md) | middle | 9.669 | 42.984 | 11.794 | 40.204 |
| sum | [AE](specialists/q13/AE/README.md) | middle | 10.609 | 45.130 | 12.387 | 43.656 |
| ranges | [D](specialists/q14/D/README.md) | middle | 9.902 | 43.083 | 10.367 | 42.480 |
| ranges | [G](specialists/q14/G/README.md) | middle | 8.747 | 44.576 | 10.540 | 43.019 |
| ranges | [R](specialists/q14/R/README.md) | middle | 9.544 | 44.658 | 10.112 | 41.273 |
| ranges | [V](specialists/q14/V/README.md) | middle | 8.673 | 46.407 | 9.876 | 43.484 |
| ranges | [AA](specialists/q14/AA/README.md) | middle | 11.776 | 45.154 | 10.704 | 40.746 |
| ranges | [AE](specialists/q14/AE/README.md) | middle | 11.084 | 46.303 | 14.099 | 42.457 |
| step | [D](specialists/q15/D/README.md) | middle | 8.590 | 40.364 | 8.715 | 38.221 |
| step | [G](specialists/q15/G/README.md) | middle | 14.712 | 51.613 | 9.776 | 41.165 |
| step | [R](specialists/q15/R/README.md) | middle | 9.290 | 41.845 | 11.364 | 45.102 |
| step | [V](specialists/q15/V/README.md) | middle | 10.173 | 45.313 | 9.058 | 40.905 |
| step | [AA](specialists/q15/AA/README.md) | middle | 10.565 | 44.376 | 9.825 | 43.203 |
| step | [AE](specialists/q15/AE/README.md) | middle | 9.496 | 43.752 | 10.094 | 42.327 |
| walk | [D](specialists/q16/D/README.md) | middle | 13.365 | 47.823 | 12.376 | 40.361 |
| walk | [G](specialists/q16/G/README.md) | middle | 11.071 | 49.949 | 11.582 | 41.556 |
| walk | [R](specialists/q16/R/README.md) | middle | 8.213 | 42.320 | 12.454 | 45.697 |
| walk | [V](specialists/q16/V/README.md) | middle | 9.127 | 42.902 | 9.219 | 38.605 |
| walk | [AA](specialists/q16/AA/README.md) | middle | 10.218 | 47.327 | 11.241 | 42.098 |
| walk | [AE](specialists/q16/AE/README.md) | middle | 8.550 | 43.514 | 11.638 | 42.995 |
| sum | [D](specialists/q13/D/README.md) | large | 9.566 | 46.277 | 8.952 | 37.388 |
| sum | [G](specialists/q13/G/README.md) | large | 8.850 | 42.307 | 10.329 | 45.472 |
| sum | [R](specialists/q13/R/README.md) | large | 12.645 | 44.851 | 15.936 | 45.673 |
| sum | [V](specialists/q13/V/README.md) | large | 15.663 | 48.178 | 10.504 | 42.003 |
| sum | [AA](specialists/q13/AA/README.md) | large | 8.908 | 44.196 | 11.523 | 41.798 |
| sum | [AE](specialists/q13/AE/README.md) | large | 9.855 | 43.262 | 12.133 | 39.880 |
| ranges | [D](specialists/q14/D/README.md) | large | 11.001 | 44.634 | 9.064 | 40.273 |
| ranges | [G](specialists/q14/G/README.md) | large | 9.115 | 41.759 | 9.221 | 41.273 |
| ranges | [R](specialists/q14/R/README.md) | large | 8.574 | 41.315 | 9.329 | 54.968 |
| ranges | [V](specialists/q14/V/README.md) | large | 8.598 | 45.618 | 11.043 | 40.984 |
| ranges | [AA](specialists/q14/AA/README.md) | large | 8.892 | 43.212 | 10.361 | 46.230 |
| ranges | [AE](specialists/q14/AE/README.md) | large | 10.245 | 48.170 | 14.288 | 44.526 |
| step | [D](specialists/q15/D/README.md) | large | 13.815 | 50.282 | 8.093 | 35.931 |
| step | [G](specialists/q15/G/README.md) | large | 10.475 | 46.941 | 15.036 | 45.529 |
| step | [R](specialists/q15/R/README.md) | large | 8.791 | 43.022 | 9.434 | 42.176 |
| step | [V](specialists/q15/V/README.md) | large | 8.475 | 44.482 | 7.975 | 36.761 |
| step | [AA](specialists/q15/AA/README.md) | large | 9.066 | 43.306 | 10.247 | 47.555 |
| step | [AE](specialists/q15/AE/README.md) | large | 9.761 | 43.844 | 10.655 | 41.187 |
| walk | [D](specialists/q16/D/README.md) | large | 13.603 | 46.934 | 14.251 | 49.448 |
| walk | [G](specialists/q16/G/README.md) | large | 8.833 | 40.164 | 12.207 | 45.333 |
| walk | [R](specialists/q16/R/README.md) | large | 10.389 | 42.835 | 13.572 | 45.653 |
| walk | [V](specialists/q16/V/README.md) | large | 13.219 | 49.001 | 10.234 | 40.548 |
| walk | [AA](specialists/q16/AA/README.md) | large | 9.553 | 45.644 | 9.425 | 42.273 |
| walk | [AE](specialists/q16/AE/README.md) | large | 11.649 | 50.657 | 11.425 | 48.212 |
