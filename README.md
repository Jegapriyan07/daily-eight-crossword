# The Daily Eight

A news crossword setter and three stateless readers. The setter learns how many answers should be accessible from headlines. The target is 5 or 6 correct per reader. Everything in the recorded run is deterministic Python. There are no model calls, API keys or paid services.

## Reproduce

Extract the ZIP and open a terminal in this directory. Use Python 3.12 (tested on 3.12.16) and substitute python3 for python as needed. No package installation or network is needed for the experiment.

```sh
python run.py
python -m unittest -v
python check_puzzle.py results/final-1.json results/final-2.json results/final-3.json
```

The first command runs five feedback cycles and evaluates the frozen result against its starting policy. It invokes the original employer checker. Use `python run.py --train-only --out practice` to show just training. Tests run a second copy in a new directory, compare every JSON with the recorded output, check the schema and provenance, and exercise both early stopping and streak resets. The sample JSON is the employer's fictional format example and is never used as input.

**Date boundary.** The bundled results are for a **31 December 2026 submission only**. If submitting on **3 January 2027**, wait until January 2 has finished in UTC (after 05:30 IST on January 3). Then run the following. Use the actual submission date if different.

```sh
python run.py --submit 2027-01-03 --out submission
python check_puzzle.py submission/final-1.json submission/final-2.json submission/final-3.json
python audit.py 2027-01-02
```

The date command uses curl and public Guardian section archives when a packet is missing. It saves the new day under news/, replays the same five training days, and uses the new packet only for the third evaluation puzzle. No feedback updates occur on the three evaluation dates. First two files stay the same. Network access, sufficient articles and matching page markup are required. The source date comes from datePublished in UTC. No substitution with unrelated news on failure. The automatic feed uses headline and short lead fragments, so inspect every new clue for ambiguity and sensitive context before sending. Do not tune the agent to that day's scores. The precise January results are unknown. A separate date-path trial with Dec 28 news completed successfully.

Regenerate the one-page PDF for new results using the optional ReportLab dependency (tested with 4.4.10).

```sh
python -m pip install reportlab==4.4.10
python notes.py submission
```

For review, use the three final JSON files, improvement.json and design.pdf **from the same output folder**, plus a repo link to the reviewed code including the new packet. Use a private repo shared with the reviewer if appropriate. Keep cache/ private. This bundle neither submits nor publishes. The requested subject is "Crossword Assignment - Your Full Name", replacing the placeholder with the name used to apply.

## Architecture and evidence

1. **news.py** reads eight news packets. Each contains the publisher title, canonical article link, publication timestamp, topic, editorial fact sentences and an unordered term index. For this run the input sentences were paraphrased during preparation, before training. No answers, masks, slot positions or difficulty tags are provided in the packets. The fresh-date path can construct its own inputs directly from pages.
2. **creator.py** proposes eligible headline terms and body names and masks each in a fact sentence. It checks source occurrence and rejects answer leakage across clues. Random restarts are seeded by date. Search grows from an across seed, enforces matching perpendicular crossings, guards word ends and side neighbours, and numbers shared starts together. It prefers the requested headline quota, all three topics, specialist diversity, distinct stories and coverage. Exact quotas can be infeasible. The search is bounded at 700 restarts and may fail on sparse news.
3. **run.py** filters the feed into separate views. A reader receives only blanked clues, slot coordinates, headline tokens and its specialist article index. No publisher URLs or solution grid cross this boundary. The referee alone checks a guess and returns one boolean. The generator in **player.py** cannot inspect the key through a scoring callback. It tries high-confidence clues first, uses confirmed crossings, attempts each slot once and treats blank guesses as misses.
4. **Learning** uses only the scores in the play records. An undershoot of two contributes +2, seven solves contributes -1, and either target score contributes zero. Average these signed errors, round, ensure a nonzero correction when needed, limit the step to two and clamp the quota to 1 through 7. The state is one integer. It never tunes the readers. No live simulations score candidate grids during placement.
5. **Evidence** is in results/train-*.json, improvement.json (including all attempts), baseline-*.json, final-*.json and evaluation.json. The same date seed, source and reader logic are used in both evaluations. See design.pdf and WALKTHROUGH.md.

### News provenance and limitations

The 46 source articles are from The Guardian. Each packet is named for the publication day. Source titles and links are reproduced for attribution. The article page parser collects all accessible article paragraphs. It counts 3 to 9 letter words, adds two occurrences per lead mention in the first 450 characters and one per capitalised mention throughout. This represents full-article reading as weighted vocabulary. Word order outside headlines, non-ASCII terms and human semantics are lost. The raw articles are excluded from distribution. The reader has no body features for other topics. A topical story may also span other subjects. Newsworthiness and accuracy require editorial review.

Optional `python audit.py` downloads all eight days' linked pages with curl and recomputes their features, using the local cache if present. Changes to publisher content, markup or access can cause a mismatch. This checks titles, dates and extraction, and cannot prove the meaning of a paraphrase. Use source URLs to inspect individual facts. Retain the recorded fixtures for replay.

This project was prepared with AI coding assistance. The runtime uses information retrieval and adaptive search. No LLM inference is represented in the results.
