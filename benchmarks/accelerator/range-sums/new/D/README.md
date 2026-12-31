# Timing error across three-frame photo strips

A sports photographer reviews a burst as candidate strips of three images showing the approach, a central moment and the follow-through. The seed chooses the camera interval and the desired time on either side of the central image, all in whole milliseconds.

The loops select the last frame, an earlier middle frame and a still earlier first frame. Each chronological triple occurs once. A strip contributes the squared error of each gap, added together. The output is the total in square milliseconds across the proof set.

Four exposures spaced 20 ms apart with target gaps of 20 and 40 ms give four scores of 400, 0, 800 and 400. Their sum is 1,600.

The model assumes regular capture without dropped frames. It measures timing alone. The total also depends on how many strips the burst permits.
