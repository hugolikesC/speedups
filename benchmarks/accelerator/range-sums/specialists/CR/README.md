# Board time for a growing round robin

The club starts with two players and adds one each week. In week w, the m = w + 2 players play C(m, 2) games. Each rank gap counts one plus the players strictly between the opponents. Every triple contributes once when its outer two players meet. The gaps therefore sum to C(m, 2) + C(m, 3).

Let A be the first game's cost including reset and handicap, B the weekly increase for both clocks together, and H the extra seconds per rank. Since w times C(m, 2) equals 3 times C(m, 3), Pascal's identity gives this total over n weeks

    A * C(n + 2, 3) + (3 * B + H) * C(n + 2, 4)

The specialist reads the timing policy from the expression and assumes this growth schedule and pairing order. Factoring both terms leaves one exact division by 24. The number of integer operations is constant. Operand sizes grow with the schedule.
