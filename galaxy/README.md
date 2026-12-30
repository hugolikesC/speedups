# Speedups Galaxy

[Download the vault](https://github.com/hugolikesC/speedups/releases/download/galaxy-v1.2.0/Speedups-Galaxy.zip) · [Preview the map](https://github.com/hugolikesC/speedups/releases/download/galaxy-v1.2.0/Galaxy-Atlas.png) · [All files and checksums](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v1.2.0)

A local Obsidian vault for reading the speed studies and recording new tests. Its 540 linked notes cover the research through [revision 2a47e80](https://github.com/hugolikesC/speedups/tree/2a47e8026cb75a6084d18a41557dd2f7ebdb2070). There are 247 reports, 42 study records, 47 manual pages, 20 short guides and a directory of 120 research roles. The remaining notes connect topics, compare findings and keep the next tests in view.

## What changed in the third edition

Open **The cost of breaking a tie** for seven studies on stable ranking. A [standalone command](../docs/sortfile.md) accelerated 15 file jobs. An [automatic Python choice](../docs/columns.md) cut total time while losing most individual comparisons. **Team BM** and **Team BP** show why both statements can hold for the Python study. Each application page gives its own medians, the work needed to break ties and a link to the input generator.

In **Research desk → Ranking**, sort by either Python version. Divide the time for the fastest fixed method across the 99 jobs by the automatic method’s time on the same job. Above one favors Automatic. [The sensitivity check](../benchmarks/accelerator/rank-route/MIX.md) shows how the outcome depends on the requests. The five worked examples and follow-ups connect each question to its timing boundary.

Open **Since the first edition** to compare the [complete command](../benchmarks/accelerator/one-shot/SUMMARY.md) with its [repeat](../benchmarks/accelerator/one-shot/REPEAT.md) and read five curator notes. The [original 500-note edition](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v1.0.0) remains the input for these tests. Keep your earlier vault separate if you edited it.

## Open the vault

1. Extract the ZIP into a new location. Keep the hidden `.obsidian` folder with the notes.
2. In Obsidian, choose [Open folder as vault](https://obsidian.md/help/manage-vaults) and select **Speedups Galaxy**.
3. Open **Start Here**. Follow **Findings** for the measured results, **Explore the galaxy** for the linked canvas or **Research desk** to edit and sort records.

Each colored point on the illustration stands for a Markdown note. The drawn lines group topics. Obsidian’s Graph view shows the actual links. For a second way to navigate, download [the linked SVG](https://github.com/hugolikesC/speedups/releases/download/galaxy-v1.2.0/Speedups-Galaxy.svg) and open it directly in a browser after registering the vault. Hover over a star to see the note title. Select a star to open that note. The center opens the canvas. The links use [Obsidian’s open action](https://obsidian.md/help/uri) and assume the folder is named **Speedups Galaxy**. Some image viewers disable links.

The eight tables cover teams, reviews, comparisons, studies, the reading list, reports, updates and ranking. Change a review’s status or priority in the Reviews table. To record a new experiment, follow **Next tests → Update checklist**. The map is a dated snapshot. The graph and tables reflect edits within Obsidian. Editing a role changes the note only. The vault has no chat access, community plugins, remote fonts or background jobs.

## Interpret the results

Start with a [comparison that included process launch](../benchmarks/accelerator/lean/RESULTS.md) and a [document study that began with inputs in memory](../benchmarks/accelerator/real-docs/RESULTS.md). A [winning first scan](../benchmarks/accelerator/headings/RESULTS.md) later [lost on many prepared inputs](../benchmarks/accelerator/heading-cases/RESULTS.md). Every result needs its starting conditions and its strongest rival.

The original reports each have 4,000 characters including the final newline. The local versions include navigation, properties and updated links. Timings, code and larger tables remain in the repository, so following those source links requires network access. The release does not bundle a Python environment or change the Speedups wheel.

## Rebuild this edition

Use a clone that includes the pinned Git revision. The builder needs Python 3.12 or later, Node, Git and the macOS Firefox application at its standard path. Node draws the background. An isolated headless Firefox profile renders the two illustrations. Reading the completed vault needs none of these build tools.

```sh
python3 -IBS galaxy/make.py ../galaxy-output
cd ../galaxy-output
shasum -a 256 -c SHA256SUMS
```

The destination must be new. The script exports the pinned tree, verifies the team data, generates notes and artwork, checks paths from home and back, validates the 551 map links, and tests a ZIP round trip. It also leaves the chart source and per-note coordinates in a separate proof folder. Rendered fonts, compression and pixels can vary across systems. On the build host the rebuild reproduced all three download files byte for byte.

The source consists of [the builder](build.py), [team evidence](teams.py), [ranking calculations](ranking.py), [the table layout](board.base.txt), [local styles](galaxy.css), [original star field](sky.js), [chart renderer](render_maps.py), [linked map](linked_atlas.py), [guide and review data](input/) and [archive checks](package_vault.py). The [release list](releases.json) and source revision stay fixed so newer results cannot silently change this edition.
