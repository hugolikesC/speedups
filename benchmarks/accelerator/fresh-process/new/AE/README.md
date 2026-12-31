# Proofreading food hall menus

A print file contains menu cards from four counters. Each card lists three to six different dishes from its counter and pairs each with a randomly chosen extra. A blank line separates cards. The file is a byte prefix, so the final card can be incomplete.

An editor picks a card and checks a catalogue phrase, an individual word, a heading or a separator. The selection is one card with probability 1/2, two to five consecutive cards with probability 3/8, or the entire file otherwise. Selections stop at the file boundary. A catalogue entry can be absent from the selection. Literal byte searches can also match parts of words.
