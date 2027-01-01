# The first answer

[Download the vault](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.2.0/Speedups-Galaxy.zip) · [Linked chart](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.2.0/First-answer-atlas.svg) · [Large preview](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.2.0/First-answer-atlas.png) · [Checksums](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.2.0/SHA256SUMS)

![The first answer. Eight color-coded routes lead to 45 reports in the new field guide.](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.2.0/First-answer-atlas.png)

Version 2.2 contains the full [original 650-note vault](../README.md#the-original-650-note-atlas-in-version-20) and 141 additional notes. Open **Start Here** for a choice of map, reading order or tool guide. The eight routes cover 45 reports, 70 sets of measurements and 15 guides to the released software. Each report has a path back to its topic, a link to the original and a next step. Read the timing boundary before comparing two results.

## Open the map

Extract **Speedups-Galaxy.zip** into a new folder and open **Speedups Galaxy** in Obsidian. Keep the hidden settings folder. Avoid merging it over any notes you have edited. The new canvas and guide have bookmarks. The older charts and team directory show their original snapshot.

For a larger interactive view open the downloaded SVG directly in a browser. Focus or hover on a star to see its title, then activate the star to open the report. Side panels lead to topic pages. The center opens the guide. The links assume Obsidian knows the correct vault by the name **Speedups Galaxy**. If two copies share that name, use the new canvas inside the desired vault. The charts require no running service. GitHub links in the notes need a connection.

## Build the supplement

Use a full clone containing the [pinned 0.43.0 revision](https://github.com/hugolikesC/speedups/tree/03c6b5c74908ee2de1afade34fbdb9c73551895d) and the [original 2.0.0 archive](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.0.0/Speedups-Galaxy.zip). The builder checks the original archive against its fixed SHA-256. It reads the archive and the named revision. It never reads a working Obsidian vault. Use Python 3.12 or later, Git, Node, macOS `sips` and Firefox in the standard macOS Applications folder.

```sh
python3 -IBS -bb galaxy/first-run/extend.py --base ../Speedups-Galaxy.zip --output ../galaxy-22
cd ../galaxy-22
shasum -a 256 -c SHA256SUMS
```

The output must be a new folder. [The renderer](art.py) uses a temporary sky and the existing offline drawing tools. [The builder](extend.py) collects changed reports and results from the pinned revision, resolves links and connects them to the [eight routes](catalog.py). It checks paths to and from home, names, bookmarks and canvas links. [The navigation layer](navigation.py) verifies every destination on the external map. Two independent writes with the same artwork must produce identical archives. Fonts and image compression can differ across systems.
