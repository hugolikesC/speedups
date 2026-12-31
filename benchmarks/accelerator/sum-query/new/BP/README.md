# Balancing light across museum displays

A museum compares lighting layouts for a row of display cases. Each case records its width in centimetres, the ambient difference in lux between its left and right edges, and its exhibition hours. A spotlight must span the full width. A bank of identical fill lights must use a different dimmer channel so staff can adjust it independently.

The spotlight adds a signed difference to the ambient reading. Each bar in the fill bank contributes another difference. Squaring the combined reading prevents opposite imbalances from canceling across layouts. The sum weights each layout by its exhibition hours, in squared lux times hours. Separate inventory numbers distinguish identical units.

The model assumes additive lighting at fixed settings. It ignores reflections and checks neither absolute brightness nor exposure limits for individual objects.
