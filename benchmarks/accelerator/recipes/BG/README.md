# Gallery label previews from a staff catalogue

A museum prepares a rotation of electronic labels for exhibits that appear most often in the latest catalogue draft. The editor sends the entire draft after each revision. Display availability can change even when the text stays the same. Staff need one ordered delivery list per revision, with each exhibit code, destination screen and every page of its caption. Entries going to the same screen keep their place in the list.

## Inputs and rules

The setup gives the number of slots, an ordered exhibit roster and the screens. Each exhibit record pairs a code with its assigned screen and caption. Each screen has a grid in columns and rows, or is unavailable. The proof desk named `Proof` always has a working grid. A frame carries catalogue bytes and absolute record or screen replacements. These take effect before routing. Exhibit codes and screen names are distinct and fixed for the run.

Codes consist of ASCII letters, digits and underscores and cannot start with a digit. Count exact case-sensitive matches of whole runs of those characters anywhere in the draft. Rank distinct codes by descending count. Roster order breaks ties and fills spare slots with absent codes. The slot count is positive and at most the roster size.

An unavailable screen sends its labels to the proof desk. Captions use ordinary single-spaced ASCII text. Wrap words to the chosen width, then group consecutive lines into pages up to the screen height. Both dimensions must be positive. The examples use words that fit each grid.

## How the stages interact

`words` tracks the fixed vocabulary across complete drafts. Its winning IDs become distinct exhibit requests in rank order. For each request, `watch` reads the exhibit record and its assigned screen. Only a failed display requires reading the proof desk grid. The resulting destination, grid and caption go to `then` for pagination. A change to an unrelated screen leaves that route and layout reusable.

The direct path translates separators to spaces, splits and counts tokens, then stably sorts the roster and lays out the selected labels afresh. Local revisions usually edit one set of cross-references. Turnover replaces the guide order and related exhibits while several screens switch availability. Finding common text, tracking dependencies and maintaining the ranking can outweigh reuse when much of the draft changes or captions are short.
