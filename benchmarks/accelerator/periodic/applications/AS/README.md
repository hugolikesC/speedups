# Tray lead time through assembly and inspection

One tick is a working day. A roster repeats every five to nine days, with separate fixture changeovers for assembly and inspection. The seven fields record kit trays, trays awaiting inspection, their respective total ages in tray-days, released trays, total tray-days at release and labor minutes including setup.

Every opening tray ages one day. Each operating cell empties its opening buffer. Assembly transfers trays and their ages to inspection. Inspection adds both to the release totals. A cell changing fixtures holds its trays. Five to ten new trays arrive at closing, already one or two days old.

The model assumes enough capacity to clear the backlog, with no scrap or rework. Each tray spends at most two working days per cell. Opening stock therefore clears within one roster. Buffers then repeat and cumulative totals grow linearly. The direct loop processes each day using the two labor rates and setup charge.
