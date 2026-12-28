# Workshop material picks and tool bookings

The workshop desk receives a complete register export and an ordered list of request numbers. It needs one instruction per number, including repeats. Each check is independent. Displaying an instruction never reserves stock or a tool.

## Register format

Each snapshot contains ASCII records separated by LF, with single spaces between fields, no blank lines and an optional final LF. An empty snapshot clears the register. Within one snapshot the last record for each kind and number wins. Missing records have no value, even if they existed in the preceding snapshot.

- `bin 1 C01 5` records five units at location C01. Material number m has primary bin 2m and overflow bin 2m + 1. Location labels are single words.
- `booking 0 5` assigns tool session 0 to request 5. A dash in place of the owner releases the session. A missing booking is also free.
- `request 4 0 4 0` asks for four units of material 0 and tool session 0. Use `-1` for no tool and `request 4 -` to close the request. Missing requests are closed.

Request numbers run from 0 through 199 and quantities from 1 through 6. The ordered catalogs in the example define 16 materials and 48 tool sessions, numbered from zero. For example, material 0 is plywood and session 0 is the Monday press.

A single bin must cover the whole quantity. The desk tries the primary bin first, then overflow. A shortage gives a restock instruction. With stock available, an unassigned session gives a booking instruction and another request's booking gives a wait instruction. Otherwise the desk returns the quantity, material and pick location.

## From snapshots to conditional queries

The direct path parses every line into a fresh register and resolves each request. The document program parses only records enclosed by two newlines within a fragment. It carries both unfinished edges. Joining two fragments completes exactly one record when both contain a newline. With no newline on one side, its bytes extend the adjacent edge. Finishing the outer edges preserves record order and the last replacement for each input.

The first complete register initializes the query engine. Each later snapshot supplies only changed input values, including removals. A request asks a shared question for its material and quantity. This child reads overflow only if needed. The parent checks a booking only after locating stock. Changing the primary bin can change which inputs matter even when a booking conflict leaves the displayed instruction unchanged.

Local exports append revisions while the desk revisits much of its list. Turnover replaces the register and list for a new session cycle. Reusing parsed records still requires joining summaries, replaying records into the register and comparing inputs. Broad changes and inexpensive lookups can leave little work to save.
