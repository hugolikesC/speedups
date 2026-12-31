# Two-link walks through a folder

How many ways can one link arrive in a folder and another leave it? Count ordered pairs of directed links. The first destination and second source must share a direct parent directory. They may be different pages. A link within one folder can pair with itself. Subfolders count separately.

The first traffic table supplies incoming counts and the second supplies outgoing counts. For each directory, multiplying the two totals counts every pairing. When both names refer to one tuple, the specialist gathers both totals in one pass. Otherwise it groups the shorter input and looks up each matching total while scanning the other. Expected work is linear in the input rows.

This measures possible connections between folders. Actual reading sequences require navigation logs.
