# Jumping over complete blending cycles

The seven counters track light and dark hopper weights, mixer contents, receiver contents, bagged mass, colour imbalance and waiting inventory. The four fixed phases dose both hoppers, trim and drain, transfer light and bag, then transfer dark and preload light. All feed amounts and the colour ratio come from the supplied schedule.

After the first cycle, every cycle opens with the light preload and an empty dark hopper. Summing those openings and the recurring feeds gives exact transfers of each colour. The imbalance increases by the ratio times total dark transfer minus total light transfer. The opening mixer and receiver contents are bagged, along with every new mix except the last.

Waiting counts opening light three times and opening dark four times per cycle. Bulk doses wait twice and trims once before the light transfer. All dark additions, including the final top-up, contribute once more. A separate formula handles each unfinished prefix.

The operation count and auxiliary storage are constant in ticks. Integer widths grow with the totals. Changing the transfer order requires a new derivation.
