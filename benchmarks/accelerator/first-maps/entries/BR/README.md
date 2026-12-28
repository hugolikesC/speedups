# Cartons for a warehouse stock transfer

A warehouse is moving stock to several sites. Each transfer line contains one product, and each line ships separately. The catalog supplies three package dimensions in millimetres. A compact integer stores the three dimensions followed by the unit count, each in a three-digit decimal field. For example, 300200100025 represents 25 units measuring 300 by 200 by 100 mm.

A standard carton has 600 by 400 by 300 mm of usable space. The warehouse uses a regular grid with the same orientation for all units of a product. Products can be turned onto any face. The policy ignores weight and assumes the measurements already include any required clearance. It does not try mixed orientations or combine separate lines.

For each of the six axis assignments, divide each carton dimension by its assigned package dimension and round down. Multiply the three counts and take the largest capacity. Round the unit count up to whole cartons at that capacity. The example fits 2 by 2 by 3 units, filling the carton exactly. It requires three cartons for 25 units. Empty lines return zero. A nonempty line with a missing dimension or no fitting orientation returns -1 for manual packing.

## Catalog construction

Each block of eight lines covers four product specifications stocked at four, two, one and one sites respectively. Multiplying the product number by an odd integer and adding a seed offset permutes residues modulo 512 times 256 times 256, a power of two. Splitting that code into three fields and adding fixed offsets preserves distinct specifications. The largest requested catalog has 4,096 product numbers, well within that range. Within a product, advancing the line slot adds 137 units modulo 1,000. That step is coprime to 1,000, so the slots for the same product have distinct quantities.

## First batch

The single-line calculation enumerates orientations directly. The batch implementation shares carton capacity by the dimension prefix, even across different quantities. It computes the nine side-to-axis quotients once per new specification and combines them into the six possible products. When the first dimension exceeds 400 mm, only the 600 mm axis can take it. Testing the two remaining assignments also gives zero capacity if that side exceeds 600 mm.

If the first 32 lines contain at most 16 distinct records, the batch also groups exact duplicates and uses the original integers to retrieve the answers in order. This sample controls work only. A misleading prefix may create an unnecessary dictionary or miss useful repetition. Every dictionary is built during the call and discarded on return.

With ordinary integer hashing, work is linear in the number of lines. Capacity storage grows with distinct specifications. Grouping exact repeats also needs space for distinct lines and the ordered lookup. Small batches and catalogs with unique dimensions may leave little opportunity to recover these setup costs.
