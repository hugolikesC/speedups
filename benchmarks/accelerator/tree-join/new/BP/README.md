# Planning factory inspections by production line

The input size counts retained specimens. Each manufactured lot supplies two to six pieces, with a shorter final lot if necessary. Consecutive lots often contain the same product. Each lot selects a specimen and a quality check required for its product. The check selects an approved station, where a bench and an inspector can be chosen independently.

Each production line receives a count of these assignments and a sum of weight products. Priority lots and primary checks each double the contribution. The reference piece in each multi-piece lot contributes negatively. A bench awaiting service contributes zero while remaining in the inventory count.

Each specimen has at most four checks, three stations per check, three benches per station and three inspectors per station. Small catalogs limit choices further. The model assumes everyone at a station can operate every bench there. It ignores scheduling conflicts and inspection duration.
