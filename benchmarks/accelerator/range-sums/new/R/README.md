# Coordinating two groups in a gallery

Two guides bring groups to a joint talk in a straight gallery of equally spaced bays. Choose three distinct bays. The outer two are starting points and the middle one hosts the talk. The western group gets a short briefing before it starts walking. The eastern group sets off immediately.

The seed sets the briefing duration and each group’s walking time per gap in whole seconds. The earlier group waits for the difference between arrival times. Squaring that wait gives extra weight to long delays. The query totals these penalties in seconds squared across all triples. Fewer than three bays give zero.

The model ignores crowds and stops along the way. Comparing galleries of different sizes would require accounting for their different numbers of triples.

Run `python3 -IBS -bb check.py` for independent checks.
