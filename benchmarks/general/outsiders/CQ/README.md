# Document rendering capacity

These workloads use the CQ `stock` operation to plan worker capacity at eight sites. Each site has twelve pools for different kinds of documents. Each snapshot contains 96 three-byte records in site order, then job class order. The fields are workers ready, workers starting and workers required. A starting worker counts toward the current target. Workers cannot move between pools.

The result contains one byte per pool in the same order. It gives the additional workers needed after accounting for starts, with zero for any surplus. For example, a pool with 14 ready, 3 starting and a target of 20 needs 3 more. Every snapshot is independent of the decisions returned by the program.

## Traffic

- **Live planning** starts with one snapshot, followed by 31 updates. A new or cancelled batch changes demand for one class across sites. One site also reports completed starts and adjusts capacity in pairs. Sites take turns reporting. A single job class occupies widely separated records, so even a small change can span most of the page.
- **Nightly review** compares 24 separate peak periods. Each night has fresh demand by class and capacity by site. This tests a batch with little continuity between pages.

The live workload combines changes across sites with local capacity reports. The original inventory example changes one product at a time. The nightly workload has independently sampled conditions instead of a gradual transition between two pages.

## Specialist

Python converts each page into a little-endian integer with one 24-bit lane per record. Masks isolate the three fields. In each lane compute 512 plus the target minus the ready and starting counts. This lies between 2 and 767, so no borrow crosses a lane boundary. Bit 9 is set exactly when the shortfall is nonnegative. Expand that bit to an eight-bit mask, keep the low byte where applicable and extract every third byte.

The method builds masks inside the call and reuses them only while page length stays fixed. Each arithmetic pass processes integers proportional to the page length. Temporary space also grows linearly. Every page incurs conversion work, including unchanged pages. The bounds depend on three unsigned byte fields. Wider counts would require revisiting the lane layout and bias.

Run `python3 -B check.py path/to/trial.py` with Python 3.10 or later. The checks cover both seeds, exact output types and order, empty and resized pages, extreme counts and a page beyond the repair size limit. The specialist also accepts the other two CQ tags for compatibility.
