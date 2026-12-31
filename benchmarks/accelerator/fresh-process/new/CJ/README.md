# Searching print queue logs

A spooler merges timestamped events from three to seven printers. Each printer has its own arrival rate, page speed and chance of a paper jam or empty tray. Short jobs are common. An interrupted job can resume or be cancelled. The snapshot ends at a byte limit, sometimes partway through a record.

One fifth of searches on average trace a job across the snapshot. Others count literal queue or status fields, or both together, over one, five or fifteen minutes. Windows end at the latest second or a sampled event. Counts describe events, so several matches can belong to one job. Each printer handles one job at a time without a backlog.
