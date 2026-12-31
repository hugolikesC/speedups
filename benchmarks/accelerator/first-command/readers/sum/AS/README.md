# Reading short objects of integer tables

The reader matches each quoted key against up to five expected ASCII identifiers. Plain spellings compare directly. A Unicode escape representing an identifier byte is exactly six bytes, so the reader can check escaped spellings without copying a decoded string. The output position also records whether that name has appeared. Empty tables return a non-nil slice.

The parser reads the first row into a local array. Empty and single-row tables need no counting pass. For longer tables it counts row openings before the next quote, checks the 16,384-row limit and minimum remaining length, then allocates the exact result size. It still validates every row and separator.

Each integer consumes at most seven digits before checking magnitude. A leading zero ends the token, so another digit fails the delimiter check. The parser reads its inputs without modifying them. It assumes the specified ASCII names and rejects files over 8 MiB.
