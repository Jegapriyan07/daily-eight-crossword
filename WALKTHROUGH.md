# Interview walkthrough

**Open with the objective.** A perfect solver score is a failure of difficulty calibration. If a reader solves four words the distance to the band is one. Seven solves has exactly the same distance in the opposite direction.

**Show a real slot.** Open results/final-3.json. The slot at row 2, column 5 starts both 3A and 3D. The same A belongs to ABHA and AVENGERS. Look at the two different source URLs, then show run.public() and run.read(). The latter removes everything except headline tokens and role-appropriate term counts. Show an actual guess in plays. Only confirmed letters can help the next guess.

**Trace a round.** Run python run.py and open results/improvement.json. The initial headline quota is two. On Dec 10 the grid fits three headline words. The scores are 3, 2 and 4. The shortfalls are 2, 3 and 1, averaging two, so the next target becomes four. On Dec 21 two readers get seven and one gets five. The controller decreases the quota from six to five. This last correction demonstrates why maximizing solves is wrong.

**Explain fairness.** All readers play the same grid. Only topic access and patience differ. Each instance has fresh local state. A boolean response allows stopping without seeing the correct string. A blank is a miss. The streak tests include one miss, a hit, then exactly the configured number of misses.

**Explain what the comparison proves.** Five training days are different, so raw round-to-round changes alone are weak evidence. Compare the starting and final quota using identical dates, seed and player. The recorded target count rose from 0/9 to 9/9. Nine measurements share three dates and correlated readers. This is a small simulation. The initial engineering prototype had only 3/9 in range and overvalued length matches. Reader phrase scoring and candidate filters were revised before the final experiment. The evaluation days were excluded from creator updates but were visible during development. A future unseen date is a stronger test.

**Discuss trade-offs.** Clues are fill-in-the-blank news sentences. A richer paraphrase model could improve variety, at the cost of introducing factual errors. Verify with independent human players next. A single control can hide opposing errors between fans, so a later version could learn topic-level quotas from more data. Avoid changing the player to hit the target during a run.
