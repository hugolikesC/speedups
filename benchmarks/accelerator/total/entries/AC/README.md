# Two recent keys for short batches

For up to 16 items, the loop skips preparation on consecutive equal inputs. It keeps the two most recent distinct prepared keys and their answers. Alternating prepared keys can therefore share results without a dictionary. A uniform input needs only one call per stage.

For longer batches, each stage can group keys independently. Above 64 keys, a sample from both ends and across the interior decides whether to try grouping. The mapper uses a table when at most half the positions are distinct. Insertion order pairs keys with their answers. Expanding prepared keys before raw keys restores every position.

Sampling can miss repeats. Distinct data still incurs a temporary tuple of prepared values. With identity preparation, five repetitions of the cycle 0, 1, 2 defeat both short-batch checks. A full dictionary would finish only three keys.
