# Wet paint for watercolour palette orders

A studio needs the total milligrams of wet paint to dispense for outstanding orders. Each row in `jobs` gives a palette code, kits ordered, kits already packed and spare sets requested. Each row in `colours` gives a palette code, pans of one shade per kit, filled pan mass and empty pan mass. Both masses are in milligrams.

An order uses every shade with the same palette code. Some kits carry two pans of a popular shade. A spare set always contains one pan per shade. For example, three unpacked kits and two spare sets require eight pans of a doubled shade.

The synthetic catalogue includes small sampler palettes and larger collections. Earlier releases attract more repeat orders. Identical orders count separately. The estimate assumes uniform fill weights per shade and excludes spills, drying losses and unused paint in dispensing equipment.
