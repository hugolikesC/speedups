# Reviewing telescope observations by survey program

A synthetic archive contains n visits. Each target gets a reference exposure followed by possible revisits. Priority targets receive more monitoring. Three targets can share a field. Each target keeps one filter band while the camera can change between nights.

A visit joins its target and camera setup. Each reduction chooses a comparison star from the target field, a flat calibration for the camera and filter together, and a bias calibration for the camera alone. These independent choices provide one to four stars, one to three flats and one to three biases. The complete count lies between n and 36n.

Each survey program counts all combinations, including flagged records. The signed score multiplies target priority by the visit sign and quality flags. References subtract and unusable choices contribute zero. This is a review score. The model omits calibration expiry, visibility and differences in star suitability between filters.
