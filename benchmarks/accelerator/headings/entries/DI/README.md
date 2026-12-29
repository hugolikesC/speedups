# Two markers per pass

A page without a hash sign has no headings. On other pages, one expression collects possible headings and fences. It consumes spaces and tabs after the marker. An empty remainder therefore passes the whitespace test for closing a fence. A carriage return stays visible.

Each loop reads two consecutive matches. If the first opens a fence, the second can only close it or leave it open. If a fence survives the first match, the same rule applies. Otherwise the second match can start a new block or contribute a heading. An extra fence fills an odd final pair and can only affect the discarded final state.

Only titles ending in a space, tab or hash sign need a closer look. The scan uses linear time and space. It keeps all matches, including those inside code blocks. On short pages, preparing pairs may cost more than it saves.
