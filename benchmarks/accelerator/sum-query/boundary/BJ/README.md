# Counting available print routes

A print service accepts jobs in several document formats. A route selects one released job, one idle worker able to render its format and one online printer at the worker's site. Rendering produces a common page format that any printer there can accept.

Each batch records its number, format, job count and jobs on hold. A worker pool records its format, site, total rendering workers and busy workers. A printer bank records its number, site, installed printers and offline printers. Each row represents a separate group, even when its counts match another row.

The generator favors common formats and concentrates extra capacity at larger sites. The result counts individual routing choices available at one instant. Choices can share a worker or printer, so the count can exceed the number of jobs that could run together. Paper and finishing requirements are uniform.
