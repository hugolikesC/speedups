# Speedups Galaxy

[Download the 2.3 vault](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.3.0/Speedups-Galaxy.zip) · [First-run field guide](first-run/README.md) · [Interactive chart](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.3.0/First-answer-atlas.svg) · [Files and checksums](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v2.3.0)

Version 2.3 has **796 linked notes** and ten canvases. Start at **Start Here** to explore 47 reports in eight groups, compare 73 sets of measurements and choose among 15 first-run guides. Each star in the new chart opens one report. The vault includes the complete earlier edition below. Keep any personal edits in your old copy by extracting the new archive to a separate folder.

![Eight routes through 47 reports on getting the first answer sooner](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.3.0/First-answer-atlas.png)

The [request mix chart](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.3.0/First-answer-mix.html) shows when the 0.44 loop wrapper beat plain Python. Save the chart and open it in a browser. The chart works offline and needs no installation. You can also read the [calculations and limits](../benchmarks/accelerator/ordinary-loops/single-count/corrected/MIX.md).

The [previous 791-note edition](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v2.2.0) remains available.

## The original 650-note atlas in version 2.0

[Download the 2.0 vault](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.0.0/Speedups-Galaxy.zip) · [Open the full chart](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.0.0/Galaxy-Atlas.png) · [All files and checksums](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v2.0.0)

An offline Obsidian field guide to faster software. Its **650 linked notes** include 250 reports, 45 study records, 47 manual pages and 151 research roles. This fourth edition covers research through [revision 85dda17b](https://github.com/hugolikesC/speedups/tree/85dda17b886960de6e816f0f2a438b8874b79295).

![Eight labeled regions surrounding a spiral galaxy. The 650 colored points stand for the notes in the vault.](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.0.0/Galaxy-Atlas.png)

## Open the vault

1. Extract the ZIP into a new location. Keep the hidden `.obsidian` folder with the notes. Keep your previous vault separate if you edited it.
2. In Obsidian, choose [Open folder as vault](https://obsidian.md/help/manage-vaults) and select **Speedups Galaxy**.
3. Open **Start Here**. Choose **Explore the galaxy** for the large map, **Choose a tool** for a recommendation or **Try a comparison** for a short worked example.

## Find the right question

| What you want to do | Start here |
| --- | --- |
| Explore by subject | Select any of eight regions on **The Galaxy**, then open a subgroup on its regional map. **All topics** lists all 58 subgroups as text. Each subgroup gives you a first note and a reason to read it. |
| Find a technique to try | Open **Find a shortcut**. Six lists group practical questions by the work you can skip, share, prepare, reorder, move or check. Every report ends with a proposed experiment. |
| Follow a measured result | **Guided reading** links related examples. **Compare two requests** follows a method through a win and a loss. |
| Find a role | **Team directory** follows the order LEADER, A through Z, AA through ET. Use the numeric order when sorting the team table. Roles record the research assignments. |
| Record your own evidence | Open **Record a tiny test** for a worked example. **Update checklist** and **New experiment** help you record the best comparison, timing boundary and failures. |

The ten table views in **Research desk** cover teams, reviews, comparisons, studies, the reading list, reports, updates, ranking, subgroups and questions. Change a review’s status or priority in the Reviews table. Local edits update the graph and tables in Obsidian. The illustrated sky is a fixed snapshot. The vault has no chat access, community plugins, remote fonts or background jobs.

## Another way to navigate

Download [the linked star chart](https://github.com/hugolikesC/speedups/releases/download/galaxy-v2.0.0/Speedups-Galaxy.svg) and open it directly in a browser after registering the vault. Hover over a point to see a title. Select one to open the note. The center opens the main canvas. There are 661 links to 652 distinct local files. The links use [Obsidian’s open action](https://obsidian.md/help/uri) and assume the folder is named **Speedups Galaxy**. Some image viewers disable links.

The colored curves group related work. Obsidian’s Graph view shows the actual links. **Start Here** embeds a small cover illustration. Larger maps open on demand. The ZIP and opening image are both smaller than in the [third edition](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v1.2.0). File sizes alone cannot tell you how long Obsidian takes to start.

## Read the evidence

The [worker comparison](../benchmarks/accelerator/work-queues/RESULTS.md) follows 734 short assignments from setup through validation. Twenty-four active workers led single batches. Twenty led refilled queues across two sizes. Find the study from **Team directory**. The [Prefix extension](../benchmarks/accelerator/rank-prefix/README.md) used short label prefixes to order records. It saved time on the combined test and lost on a reverse-ordered rail archive.

The [twelve-limit comparison](../benchmarks/accelerator/rank-width/RESULTS.md) shows how asking for one more ranked row changed the method the package used. **The cost of breaking a tie** connects that result to the earlier trials. In **Research desk → Ranking**, sort the 99 earlier applications by either Python version. A value above one favors the automatic choice over the fastest fixed control for the set. Compare **Team BM** with **Team BP** to see why [the mix of requests](../benchmarks/accelerator/rank-route/MIX.md) matters.

**Since the first edition** compares a [complete launch](../benchmarks/accelerator/one-shot/SUMMARY.md) with its [repeat](../benchmarks/accelerator/one-shot/REPEAT.md). The [original 500-note edition](https://github.com/hugolikesC/speedups/releases/tag/galaxy-v1.0.0) remains the input for these tests. A [winning first scan](../benchmarks/accelerator/headings/RESULTS.md) later [lost on many prepared inputs](../benchmarks/accelerator/heading-cases/RESULTS.md).

Each source report has 4,000 Unicode characters, counting any trailing newline. Local versions add navigation, properties and updated links. The proposed variations are questions for future testing. Code, large tables and raw timings remain on GitHub. Opening those links requires a connection.

## Rebuild the 2.0 edition

Use a clone that includes the pinned Git revision. Building needs Python 3.12 or later, Git, Node, macOS `sips` and the macOS Firefox application at its standard path. Node draws the sky. A separate offline Firefox profile renders the twelve illustrations. Reading the vault needs none of these tools.

```sh
python3 -IBS galaxy/make.py ../galaxy-output
cd ../galaxy-output
shasum -a 256 -c SHA256SUMS
```

Choose a new destination. The [builder](make.py) exports the pinned tree. It verifies the team data, renders all notes, checks paths from home and back, validates links in nine canvases and the star chart, and tests a ZIP round trip. Chart sources and per-note coordinates go in a separate proof folder. Fonts, pixels and compression can vary across systems.

Browse the [note assembly](build.py), [topic index](topics.py), [questions and routes](input/edition4/), [team evidence](teams.py), [ranking analysis](ranking.py), [table layout](board.base.txt), [illustrations and styles](plates/), [renderer](render_maps.py), [linked map](linked_atlas.py) and [archive checks](package_vault.py). The [release list](releases.json) and source revision stay fixed so newer results cannot silently change this edition.
