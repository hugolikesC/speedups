# Rechecking Joint on 18 fresh interpreters

The [original comparison](../RESULTS.md) used one process per group. The [repeat](py313.json) measures the same records with CPython 3.13.18 and orjson 3.13.0 on Darwin arm64. See the [plan](PLAN.md) for the independent process seeds, order and primary comparison. Results describe a single host.

Fresh starts with new dictionaries made using the standard JSON decoder. Warm calls the method once on those dictionaries before starting the clock. Pipeline includes orjson.loads on the in-memory array and disposal of the decoded inputs. All three include binding and encoding, keep every reply alive until the clock stops and exclude process startup and loading. Decoding the same bytes can change how keys and values are shared compared with the original generator.

Within a worker take the mean of two measurements per stream and method, then sum across the group. Times are medians of worker totals in ms. Ratios are medians of paired worker ratios and may differ from dividing the two median times. Ratios above one favor Joint. Wins require a strictly lower time. Sealed contains the ten additional streams, and documents contains four public exports. A is the implementation in release 0.16.

| Group | Clock | Baseline | Baseline ms | Joint ms | Median | Min | Max | Joint wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sealed | Fresh | orjson | 1.300 | 0.883 | 1.466× | 1.414× | 1.574× | 18/18 |
| sealed | Fresh | A | 0.952 | 0.883 | 1.078× | 0.993× | 1.102× | 17/18 |
| sealed | Warm | orjson | 1.135 | 0.792 | 1.437× | 1.386× | 1.540× | 18/18 |
| sealed | Warm | A | 0.856 | 0.792 | 1.086× | 1.032× | 1.159× | 18/18 |
| sealed | Pipeline | orjson | 3.740 | 3.359 | 1.113× | 1.104× | 1.206× | 18/18 |
| sealed | Pipeline | A | 3.439 | 3.359 | 1.023× | 0.981× | 1.085× | 17/18 |
| documents | Fresh | orjson | 1.275 | 0.637 | 1.921× | 1.792× | 2.132× | 18/18 |
| documents | Fresh | A | 0.727 | 0.637 | 1.124× | 1.046× | 1.186× | 18/18 |
| documents | Warm | orjson | 0.976 | 0.526 | 1.830× | 1.689× | 2.274× | 18/18 |
| documents | Warm | A | 0.606 | 0.526 | 1.158× | 1.094× | 1.246× | 18/18 |
| documents | Pipeline | orjson | 3.075 | 2.578 | 1.202× | 1.162× | 1.310× | 18/18 |
| documents | Pipeline | A | 2.658 | 2.578 | 1.032× | 1.000× | 1.080× | 18/18 |

## Sealed by stream

| Stream | Clock | Baseline | Baseline ms | Joint ms | Median | Min | Max | Joint wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| bike-docks/174937 | Fresh | orjson | 0.309 | 0.191 | 1.628× | 1.501× | 2.179× | 18/18 |
| bike-docks/174937 | Fresh | A | 0.183 | 0.191 | 0.958× | 0.880× | 1.046× | 1/18 |
| bike-docks/174937 | Warm | orjson | 0.281 | 0.187 | 1.513× | 1.301× | 1.777× | 18/18 |
| bike-docks/174937 | Warm | A | 0.178 | 0.187 | 0.964× | 0.846× | 1.153× | 3/18 |
| bike-docks/174937 | Pipeline | orjson | 0.909 | 0.808 | 1.122× | 1.083× | 1.260× | 18/18 |
| bike-docks/174937 | Pipeline | A | 0.806 | 0.808 | 0.994× | 0.960× | 1.026× | 6/18 |
| bike-docks/632473 | Fresh | orjson | 0.297 | 0.187 | 1.578× | 1.488× | 1.932× | 18/18 |
| bike-docks/632473 | Fresh | A | 0.185 | 0.187 | 0.984× | 0.835× | 1.106× | 6/18 |
| bike-docks/632473 | Warm | orjson | 0.282 | 0.186 | 1.515× | 1.388× | 1.714× | 18/18 |
| bike-docks/632473 | Warm | A | 0.183 | 0.186 | 0.979× | 0.905× | 1.100× | 6/18 |
| bike-docks/632473 | Pipeline | orjson | 0.941 | 0.833 | 1.136× | 1.081× | 1.366× | 18/18 |
| bike-docks/632473 | Pipeline | A | 0.824 | 0.833 | 0.995× | 0.915× | 1.058× | 7/18 |
| cold-chain/174937 | Fresh | orjson | 0.062 | 0.045 | 1.378× | 1.205× | 1.502× | 18/18 |
| cold-chain/174937 | Fresh | A | 0.045 | 0.045 | 0.987× | 0.800× | 1.115× | 5/18 |
| cold-chain/174937 | Warm | orjson | 0.062 | 0.044 | 1.402× | 1.097× | 1.583× | 18/18 |
| cold-chain/174937 | Warm | A | 0.044 | 0.044 | 0.987× | 0.748× | 1.146× | 4/18 |
| cold-chain/174937 | Pipeline | orjson | 0.203 | 0.184 | 1.089× | 1.027× | 1.196× | 18/18 |
| cold-chain/174937 | Pipeline | A | 0.184 | 0.184 | 1.003× | 0.921× | 1.031× | 11/18 |
| cold-chain/632473 | Fresh | orjson | 0.061 | 0.044 | 1.386× | 1.330× | 1.541× | 18/18 |
| cold-chain/632473 | Fresh | A | 0.044 | 0.044 | 0.992× | 0.950× | 1.092× | 5/18 |
| cold-chain/632473 | Warm | orjson | 0.061 | 0.044 | 1.395× | 1.308× | 1.524× | 18/18 |
| cold-chain/632473 | Warm | A | 0.043 | 0.044 | 0.991× | 0.887× | 1.251× | 5/18 |
| cold-chain/632473 | Pipeline | orjson | 0.201 | 0.183 | 1.093× | 0.663× | 1.413× | 17/18 |
| cold-chain/632473 | Pipeline | A | 0.184 | 0.183 | 1.002× | 0.610× | 1.216× | 10/18 |
| ledger/174937 | Fresh | orjson | 0.089 | 0.054 | 1.600× | 1.394× | 1.799× | 18/18 |
| ledger/174937 | Fresh | A | 0.054 | 0.054 | 1.004× | 0.692× | 1.132× | 10/18 |
| ledger/174937 | Warm | orjson | 0.083 | 0.053 | 1.557× | 1.360× | 1.784× | 18/18 |
| ledger/174937 | Warm | A | 0.054 | 0.053 | 1.003× | 0.857× | 1.639× | 10/18 |
| ledger/174937 | Pipeline | orjson | 0.260 | 0.223 | 1.162× | 1.097× | 2.060× | 18/18 |
| ledger/174937 | Pipeline | A | 0.224 | 0.223 | 1.003× | 0.952× | 1.027× | 11/18 |
| ledger/632473 | Fresh | orjson | 0.092 | 0.054 | 1.635× | 1.172× | 1.866× | 18/18 |
| ledger/632473 | Fresh | A | 0.054 | 0.054 | 1.001× | 0.651× | 1.073× | 11/18 |
| ledger/632473 | Warm | orjson | 0.081 | 0.053 | 1.537× | 1.331× | 1.823× | 18/18 |
| ledger/632473 | Warm | A | 0.053 | 0.053 | 1.003× | 0.837× | 1.111× | 12/18 |
| ledger/632473 | Pipeline | orjson | 0.253 | 0.222 | 1.141× | 1.050× | 1.180× | 18/18 |
| ledger/632473 | Pipeline | A | 0.221 | 0.222 | 0.998× | 0.921× | 1.081× | 9/18 |
| locale-pack/174937 | Fresh | orjson | 0.111 | 0.098 | 1.115× | 0.890× | 1.282× | 17/18 |
| locale-pack/174937 | Fresh | A | 0.112 | 0.098 | 1.138× | 0.960× | 1.268× | 17/18 |
| locale-pack/174937 | Warm | orjson | 0.079 | 0.063 | 1.206× | 1.113× | 1.356× | 18/18 |
| locale-pack/174937 | Warm | A | 0.073 | 0.063 | 1.164× | 1.009× | 1.297× | 18/18 |
| locale-pack/174937 | Pipeline | orjson | 0.290 | 0.279 | 1.044× | 0.849× | 1.064× | 14/18 |
| locale-pack/174937 | Pipeline | A | 0.293 | 0.279 | 1.051× | 0.770× | 1.112× | 15/18 |
| locale-pack/632473 | Fresh | orjson | 0.111 | 0.100 | 1.099× | 1.034× | 1.393× | 18/18 |
| locale-pack/632473 | Fresh | A | 0.113 | 0.100 | 1.124× | 1.071× | 1.177× | 18/18 |
| locale-pack/632473 | Warm | orjson | 0.075 | 0.064 | 1.171× | 1.052× | 1.219× | 18/18 |
| locale-pack/632473 | Warm | A | 0.074 | 0.064 | 1.151× | 0.935× | 1.306× | 17/18 |
| locale-pack/632473 | Pipeline | orjson | 0.295 | 0.280 | 1.045× | 0.956× | 1.200× | 17/18 |
| locale-pack/632473 | Pipeline | A | 0.300 | 0.280 | 1.049× | 1.031× | 1.139× | 18/18 |
| publication/174937 | Fresh | orjson | 0.071 | 0.047 | 1.481× | 1.252× | 2.254× | 18/18 |
| publication/174937 | Fresh | A | 0.078 | 0.047 | 1.624× | 1.309× | 1.688× | 18/18 |
| publication/174937 | Warm | orjson | 0.063 | 0.045 | 1.395× | 1.237× | 1.598× | 18/18 |
| publication/174937 | Warm | A | 0.075 | 0.045 | 1.668× | 1.530× | 1.790× | 18/18 |
| publication/174937 | Pipeline | orjson | 0.194 | 0.167 | 1.125× | 1.078× | 1.282× | 18/18 |
| publication/174937 | Pipeline | A | 0.199 | 0.167 | 1.177× | 1.080× | 1.252× | 18/18 |
| publication/632473 | Fresh | orjson | 0.066 | 0.046 | 1.429× | 1.001× | 1.679× | 18/18 |
| publication/632473 | Fresh | A | 0.072 | 0.046 | 1.591× | 0.791× | 1.790× | 17/18 |
| publication/632473 | Warm | orjson | 0.061 | 0.044 | 1.415× | 1.198× | 1.721× | 18/18 |
| publication/632473 | Warm | A | 0.071 | 0.044 | 1.646× | 1.312× | 1.867× | 18/18 |
| publication/632473 | Pipeline | orjson | 0.184 | 0.160 | 1.138× | 1.075× | 1.296× | 18/18 |
| publication/632473 | Pipeline | A | 0.190 | 0.160 | 1.177× | 1.113× | 2.373× | 18/18 |

## Documents by stream

| Stream | Clock | Baseline | Baseline ms | Joint ms | Median | Min | Max | Joint wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| documents-lines | Fresh | orjson | 0.150 | 0.113 | 1.310× | 1.168× | 1.750× | 18/18 |
| documents-lines | Fresh | A | 0.150 | 0.113 | 1.289× | 1.151× | 1.467× | 18/18 |
| documents-lines | Warm | orjson | 0.117 | 0.097 | 1.189× | 1.083× | 1.621× | 18/18 |
| documents-lines | Warm | A | 0.132 | 0.097 | 1.360× | 1.086× | 1.450× | 18/18 |
| documents-lines | Pipeline | orjson | 0.419 | 0.399 | 1.055× | 1.030× | 1.481× | 18/18 |
| documents-lines | Pipeline | A | 0.437 | 0.399 | 1.102× | 1.071× | 1.308× | 18/18 |
| documents-pages | Fresh | orjson | 0.062 | 0.059 | 1.050× | 0.928× | 1.147× | 15/18 |
| documents-pages | Fresh | A | 0.076 | 0.059 | 1.300× | 1.123× | 1.481× | 18/18 |
| documents-pages | Warm | orjson | 0.026 | 0.021 | 1.224× | 1.048× | 1.288× | 18/18 |
| documents-pages | Warm | A | 0.041 | 0.021 | 1.918× | 1.688× | 2.179× | 18/18 |
| documents-pages | Pipeline | orjson | 0.138 | 0.132 | 1.037× | 0.975× | 1.351× | 16/18 |
| documents-pages | Pipeline | A | 0.150 | 0.132 | 1.137× | 1.073× | 1.196× | 18/18 |
| documents-passages | Fresh | orjson | 0.105 | 0.089 | 1.174× | 1.154× | 1.530× | 18/18 |
| documents-passages | Fresh | A | 0.110 | 0.089 | 1.241× | 1.189× | 1.630× | 18/18 |
| documents-passages | Warm | orjson | 0.059 | 0.043 | 1.351× | 1.266× | 1.455× | 18/18 |
| documents-passages | Warm | A | 0.064 | 0.043 | 1.482× | 1.368× | 1.662× | 18/18 |
| documents-passages | Pipeline | orjson | 0.225 | 0.211 | 1.081× | 0.980× | 1.140× | 17/18 |
| documents-passages | Pipeline | A | 0.227 | 0.211 | 1.092× | 0.992× | 1.167× | 16/18 |
| documents-tables | Fresh | orjson | 0.963 | 0.376 | 2.450× | 2.200× | 2.736× | 18/18 |
| documents-tables | Fresh | A | 0.387 | 0.376 | 1.006× | 0.861× | 1.158× | 12/18 |
| documents-tables | Warm | orjson | 0.763 | 0.364 | 2.092× | 1.872× | 2.854× | 18/18 |
| documents-tables | Warm | A | 0.365 | 0.364 | 1.013× | 0.948× | 1.137× | 13/18 |
| documents-tables | Pipeline | orjson | 2.286 | 1.828 | 1.248× | 1.202× | 1.365× | 18/18 |
| documents-tables | Pipeline | A | 1.823 | 1.828 | 0.994× | 0.972× | 1.024× | 7/18 |
