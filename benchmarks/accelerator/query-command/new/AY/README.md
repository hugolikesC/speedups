# Paper bands for a rotating book display

A library network allocates one set of sleeved books to each display stand. Planners consider every cyclic shift of the ordered sets over the stands. Each set visits each stand once across these candidate layouts. Matching shelf codes leave existing labels visible. Otherwise every copy needs a new paper band.

A sleeve row gives the home shelf code, copy count, front width and thickness. A stand row gives the destination code, paper width, seam overlap and trim at each end. Dimensions are millimetres. A band wraps around both covers and both narrow sides.

The sum gives square millimetres of paper across all layouts. Dividing by the layout count gives the mean per layout. Branches share two popular codes and vary their other selections. The estimate assumes rectangular books and ignores roll ends, failed cuts and transport.
