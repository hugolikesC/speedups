# Forecast error for two cloud services sharing a node

A scheduler predicts next minute’s demand by carrying forward the current readings. Each trace records CPU in millicores and resident memory in MiB before and after one minute. API cache use subsides slowly after traffic bursts. Render jobs hold memory until completion.

Pair every API minute with every render minute to model independent schedules. Add both services’ forecast errors before squaring so opposite changes can cancel. Normalize CPU by 4,000 millicores and memory by 16,384 MiB. The formula uses a common denominator of 2,048,000. Divide the result by that denominator squared and the number of pairs for the mean combined squared error.

The model omits synchronized demand, resource contention and throttling.
