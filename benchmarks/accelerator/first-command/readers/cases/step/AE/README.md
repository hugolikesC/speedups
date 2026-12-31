# Reading sparse schedules

Idle schedules often contain long runs of zeros. The smallest document has one field and one matrix. A second uses sixteen narrow matrices with signed zero, both offset limits and mixed whitespace. A third fills exactly 128 KiB by padding the gap before the final two-row matrix. The compact fourth document reaches both dimension limits and the largest tick count with one nonzero entry per row.

The invalid documents lose the last offset, spell zero as -00, omit a closing bracket or supply an 8193-digit tick count. The checker compares complete nested lists with the standard JSON decoder and checks shapes and integer bounds separately. It converts the long token in small blocks so a configurable digit limit cannot hide the range error. No schedule runs.
