# Word ranking across fresh processes

Each process repeats the same [public history](../README.md). Each line uses 12 measured calls per method after warmup. The [plan](PLAN.md) fixes the order, costs and success criterion. Full is the fastest median among four complete counts selected per process and period. Prototype is the earlier incremental method. Package is WordRanking. Ratios above one favor the package.

## CPython 3.13.18 on Darwin arm64

### Whole history

| Process | Fastest full | Full ms | Prototype ms | Package ms | Full / package | Prototype / package |
|---|---|---:|---:|---:|---:|---:|
| [1](py313-1.json) | Split | 6.910229 | 1.547916 | 1.566979 | 4.4099 | 0.9878 |
| [2](py313-2.json) | Split | 5.912458 | 1.313083 | 1.304917 | 4.5309 | 1.0063 |
| [3](py313-3.json) | Split | 6.604750 | 1.430625 | 1.468562 | 4.4974 | 0.9742 |
| [4](py313-4.json) | Split | 6.240833 | 1.428021 | 1.393500 | 4.4785 | 1.0248 |
| [5](py313-5.json) | Split | 6.210667 | 1.448625 | 1.443167 | 4.3035 | 1.0038 |
| [6](py313-6.json) | Split | 6.078104 | 1.428791 | 1.381166 | 4.4007 | 1.0345 |
| [7](py313-7.json) | Split | 5.982397 | 1.376834 | 1.347479 | 4.4397 | 1.0218 |
| [8](py313-8.json) | Split | 5.937396 | 1.297396 | 1.307854 | 4.5398 | 0.9920 |

* Fastest full count had a median ratio of 4.4591×, range 4.3035–4.5398×. The package won 8 of 8, with 0 ties.
* Earlier prototype had a median ratio of 1.0050×, range 0.9742–1.0345×. The package won 5 of 8, with 0 ties.

### First answer

| Process | Fastest full | Full ms | Prototype ms | Package ms | Full / package | Prototype / package |
|---|---|---:|---:|---:|---:|---:|
| [1](py313-1.json) | Split | 0.094021 | 0.140479 | 0.143271 | 0.6562 | 0.9805 |
| [2](py313-2.json) | Split | 0.080417 | 0.114208 | 0.112959 | 0.7119 | 1.0111 |
| [3](py313-3.json) | Split | 0.087729 | 0.135417 | 0.135770 | 0.6462 | 0.9974 |
| [4](py313-4.json) | Split | 0.084208 | 0.132000 | 0.123688 | 0.6808 | 1.0672 |
| [5](py313-5.json) | Split | 0.090813 | 0.129625 | 0.129083 | 0.7035 | 1.0042 |
| [6](py313-6.json) | Split | 0.084187 | 0.124605 | 0.123562 | 0.6813 | 1.0084 |
| [7](py313-7.json) | Split | 0.084896 | 0.122021 | 0.124313 | 0.6829 | 0.9816 |
| [8](py313-8.json) | Split | 0.079334 | 0.113062 | 0.111584 | 0.7110 | 1.0133 |

* Fastest full count had a median ratio of 0.6821×, range 0.6462–0.7119×. The package won 0 of 8, with 0 ties.
* Earlier prototype had a median ratio of 1.0063×, range 0.9805–1.0672×. The package won 5 of 8, with 0 ties.

## CPython 3.15.3 on Darwin arm64

### Whole history

| Process | Fastest full | Full ms | Prototype ms | Package ms | Full / package | Prototype / package |
|---|---|---:|---:|---:|---:|---:|
| [1](py315-1.json) | Split | 6.435187 | 1.369875 | 1.385458 | 4.6448 | 0.9888 |
| [2](py315-2.json) | Split | 6.151313 | 1.317209 | 1.355208 | 4.5390 | 0.9720 |
| [3](py315-3.json) | Split | 6.444083 | 1.378209 | 1.362604 | 4.7292 | 1.0115 |
| [4](py315-4.json) | Split | 6.128812 | 1.380521 | 1.361375 | 4.5019 | 1.0141 |
| [5](py315-5.json) | Split | 6.165458 | 1.298687 | 1.280209 | 4.8160 | 1.0144 |
| [6](py315-6.json) | Split | 6.500729 | 1.400375 | 1.412605 | 4.6019 | 0.9913 |
| [7](py315-7.json) | Split | 6.270229 | 1.347166 | 1.337792 | 4.6870 | 1.0070 |
| [8](py315-8.json) | Split | 6.271688 | 1.314917 | 1.312062 | 4.7800 | 1.0022 |

* Fastest full count had a median ratio of 4.6659×, range 4.5019–4.8160×. The package won 8 of 8, with 0 ties.
* Earlier prototype had a median ratio of 1.0046×, range 0.9720–1.0144×. The package won 5 of 8, with 0 ties.

### First answer

| Process | Fastest full | Full ms | Prototype ms | Package ms | Full / package | Prototype / package |
|---|---|---:|---:|---:|---:|---:|
| [1](py315-1.json) | Split | 0.086896 | 0.123958 | 0.123896 | 0.7014 | 1.0005 |
| [2](py315-2.json) | Split | 0.081750 | 0.120105 | 0.118479 | 0.6900 | 1.0137 |
| [3](py315-3.json) | Split | 0.086480 | 0.129354 | 0.121875 | 0.7096 | 1.0614 |
| [4](py315-4.json) | Split | 0.086375 | 0.123417 | 0.123625 | 0.6987 | 0.9983 |
| [5](py315-5.json) | Split | 0.081062 | 0.118104 | 0.113458 | 0.7145 | 1.0409 |
| [6](py315-6.json) | Split | 0.093417 | 0.132604 | 0.127855 | 0.7307 | 1.0372 |
| [7](py315-7.json) | Split | 0.085292 | 0.127145 | 0.123000 | 0.6934 | 1.0337 |
| [8](py315-8.json) | Split | 0.087938 | 0.120624 | 0.117958 | 0.7455 | 1.0226 |

* Fastest full count had a median ratio of 0.7055×, range 0.6900–0.7455×. The package won 0 of 8, with 0 ties.
* Earlier prototype had a median ratio of 1.0282×, range 0.9983–1.0614×. The package won 7 of 8, with 0 ties.

The package passed the 2× whole-history criterion across all 16 processes. These processes share one input, one host and a fixed hash seed.
