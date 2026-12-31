# Streaming a link index with each directory

An offline reader needs the whole link graph to follow references across directories. How many bytes would it save by sending one copy per directory instead of embedding a copy in every document?

Assume each document record contains three four-byte integers for the document ID and the two list lengths. Each outgoing and incoming neighbour ID occupies four more bytes. The result is the signed difference between the two payload sizes. A positive value means directory delivery saves bytes.

The specialist counts redundant copies using direct directory membership. It calculates the global index size separately and multiplies the two totals. This takes linear work and constant auxiliary space. Every row contributes, including duplicates. The model excludes compression, transfer headers and sharing across directories.
