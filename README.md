# Best Ball

Local Streamlit research app for the 2026 DraftKings best-ball draft archive.

## Run

From a terminal opened in the **Best Ball** folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run App.py
```

On subsequent launches activate the environment and run the last command. The main page intentionally displays only Best Ball.

## Pages

1. **Team Structures** — Exact RB/WR/QB/TE totals and grouped Core (RB+WR)/QB/TE totals, ranked side by side in separate tabs.
2. **Structures by Draft** — Filter by draft slot and first 1, 3, 5, or 10 selections, retain the order of all four positions or switch to the combined-core timing view. See associated final structures, up to three supported successful goals with actual historical example paths, premium timing, and inspect known top-scoring rosters.
3. **Draft Assistant** — Choose slot, build your position sequence through 20 rounds, compare next positions both at your slot and across all slots, undo/reset, optionally set a feasible final roster target. Exact positions stay separate. Compare goal structures and the round of each QB/TE in the premium timing tab. Optionally enter or upload player rankings (see below).
4. **Draft Position Breakdown** — First/second/third finishes by slot; select a slot and review the highest known-scoring teams and every pick.
5. **Player Distributions** — Actual playoff and placement counts per player, select a player to inspect the best-scoring teams, exclude teams containing any of several names or require teams containing all selected names. Compare the original results of the remaining teams; standings are never recalculated.
6. **Round Position Results** — Each of the four positions for all 20 rounds, with capped league rates, hit rates, team rates, and actual first/second/third counts. Filter by slot and inspect round/position rosters.
7. **Point Goals** — Weekly score box plots (min/max whiskers, quartiles, median, mean, 150-point adjustable reference), season total distributions for first/second/third, the 14-week goal, room cutoff and the third-place gap.

## League-adjusted success rate

For a matching group, per-room available advancement spots = min(2, number of matching teams). Sum actual advancing matching teams across evaluable rooms and divide by the sum of those capped available spots. For any single-placement objective, the cap is 1.

| Matching teams in one room | Advancing teams | League rate |
|---:|---:|---:|
| 12 | 2 | 2/2 = 100% |
| 2 | 2 | 2/2 = 100% |
| 2 | 1 | 1/2 = 50% |
| 1 | 1 | 1/1 = 100% |
| 2 | 0 | 0/2 = 0% |

When both qualifiers have the same structure, that structure has both successes. Across rooms, rates pool numerator and denominator rather than averaging room percentages. **League hit rate** is separately the share of eligible rooms where at least one matching team succeeds. **Team rate** is the number of successful teams / resolved matching teams, with no cap. All three are descriptive; league rate is not a predictive probability.

Rank supported groups by the chosen rate (default league rate), then by opportunities and actual successes. Groups with fewer than 5 evaluated teams (or a higher chosen minimum) appear below supported groups regardless of rate; sparse groups remain visible. No smoothing or pseudocounts. Actual counts include reported outcomes, including an estimated third-place identity; individual third-place rate requires confirmed third identity. Rooms with incomplete boards or unresolved matching outcomes are excluded from the capped league denominator. Every table includes actual first, second, third and advanced counts.

## Draft assistant logic

Exact RB/WR/QB/TE order is the preferred historical comparison, then the same exact counts if the sample is sparse. The unconditional same-round benchmark is separately identified, not passed off as a continuation. Only the explicitly named premium timing tab combines RB and WR. Goal examples show actual successful paths, not optimum or forecast sequences; unique full paths are inherently small samples. The target enforces 20 total picks and minimum starter counts for RB, WR, QB and TE. The user supplies the available player population; no live ranking or availability is inferred.

### Future ranking integration

Copy `data/rankings_template.csv` to `data/rankings.csv`, fill it with columns `Player,Position,Rank` (positive overall rank, lower is better), and reload data. Alternatively upload a rankings CSV or manually enter candidate names, positions and ranks in the assistant. Select only players still available. The comparison shows current overall pick minus player rank (positive = available later than ranked). Feasible players within an adjustable band of the best feasible rank are compared by supported **conditional position league rate** (same slot preferred, then all slots). If any near-band feasible player lacks supported evidence, rank order is used instead. Outside the band, prioritize rank rather than treating position history as a player projection. The default band is five ranking spots, adjustable in the UI. This is an explicit initial decision rule, not a trained model; actual ranking data and player-level projections have not been supplied.

## Data coverage

39 rooms, 468 roster records, 466 complete draft sequences, 9,358 picks, 1,481 regular-season team-week snapshots. There are 76 known qualifiers and unresolved second/third outcomes in two rooms. Not every team has a reported score, and not every qualifying team has weekly values. Playoff Round 2 screenshots are preserved in raw data and generated tables, but opponent draft sequences are unknown and the comparators are selected winners/runners-up; they are not included in regular-season draft-order statistics. No missing picks, scores, or unknown placements are invented. The historical precomputed CSV summaries are retained for provenance; the Streamlit pages recalculate statistics from the room, picks, drafts, and weeks tables using the revised league metric. The provisional weekly alignment checkbox is off by default. Known third-place scores without a slot are included only in score distributions, not assigned to a roster.

The archive contains observed results from one season, so percent figures reflect the sample, not validated probabilities for future seasons.

## Source layout

- `App.py` — Home.
- `pages/` — Seven research pages.
- `src/analysis.py` — Testable statistical and conditional strategy engine, including value comparison.
- `src/ui.py` — Shared UI components.
- `data/raw/2026/` — Source draft board transcriptions, metadata and playoff snapshots.
- `data/tables/` — Generated CSVs; see DATA_ARCHIVE.md for schema and coverage.
- `src/build_data.py`, `src/build_playoffs.py` — Data regeneration.
- `tests/` — Archive and statistical validation.

After editing data, regenerate and validate from the project root:

```bash
python -m src.build_data
python -m unittest discover -s tests
```

Click **Reload data** in the app's sidebar after replacing data files.
