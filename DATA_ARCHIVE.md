# 2027 Best Ball Draft Lab
Research-first archive of 2026 12-team, 20-round best ball contests. Phase 1 measures Weeks 1–14 advancement (top two); postseason research is separate. No assumed guarantee of advancement or profitability. Draft-day rankings/tiers are optional inputs.

## Start
```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/build_data.py
streamlit run App.py
```

Open any CSV in data/tables in Apple Numbers. The raw JSON and semicolon-delimited board text in data/raw/2026 are the source of truth. Each new draft gets a matching draft_NNN.json and draft_NNN_board.txt. Run the builder after edits; generated CSVs should not be edited directly. A board row is one round, ordered by slots 1–12 (not pick order on even rounds). Board entries are player|position|team|1, with the final 1 only if the screenshot displays a team logo. Draft ID includes season. The builder validates positional counts, recreates snake picks, derives stacks and weekly summaries. Original floor-rounded whole-point weekly score snapshots and separately supplied exact final totals are retained. Weekly rank thresholds are captured only when an observed score is attached to that specific rank.

## Data quality
Draft 1: all 240 entries transcribed; all 12 positional count totals checked. The top two slot assignments use the explicit winner/mover slots and exact totals; original reversed weekly headings remain in raw data. Third place is provisionally assigned to slot 12 and 1,888.62 points, per the user’s estimate; the confidence flag is retained. Opponent board display names can be abbreviated; the alias mapping is deliberately conservative and will be reviewed across drafts. A player advancement percentage is valid only for captured complete rooms, and small sample sizes must be shown. All data shares one NFL season, so no causal or predictive claims follow from counts alone.

## Roadmap
1. Finish all draft-room data and scoring audit.
2. Analyze roster paths, slots, positional timing, rookie usage, stacks, players, and draft date. Compare eligible teams with the full-room denominator.
3. Add weekly DK player scoring and optimal-lineup replay; then separate playoff outcomes.
4. Create a conditional playbook using draft-day tiers, slot and prior picks; test on additional seasons/holdouts before interpreting as predictions.

## Bye weeks
Draft 5 first displayed the complete 32-team bye schedule. The builder assigns bye weeks by draft-day NFL team and records the source draft ID. Earlier drafts use that map retrospectively; this does not imply the information was available at their draft date. FA/no team is unknown. Roster bye exposure is a count of scheduled absences only, not actual player availability.

## Incomplete boards
Mark unobserved cells as MISSING and provide their overall picks in missing_picks. Draft 7 has two missing selections (overall 239, 240). Captured rosters remain available for outcomes but incomplete rosters are excluded from construction distributions. Player counts show observed appearances and a separate rate for fully captured rooms.

## Portfolio drafter
The bfox_14 entry stays in the portfolio regardless of who selected the roster. Raw JSON may specify `drafter`; Draft 15 was drafted by Izzy. Earlier and unspecified records default to Brandon (marked assumed default). Use drafter-level comparisons descriptively, with sample sizes.

## Partial weekly results
For fewer than 14 reported weekly scores, preserve supplied entries and document assumed week alignment in `weekly_alignment_status`. Missing weeks are not zero. Weekly counts and floor-rounded sums cover recorded weeks only; do not calculate a full-season reconciliation difference until all 14 weeks are present. Draft 19 third place has 13 consecutive entries provisionally assigned to weeks 1–13.

## Contest types
Draft 24 is the first Chain-Mover entry; prior recorded drafts are Millionaire entries. The exact contest title is retained in the drafts table and displayed in the app, including a by-contest overview. Entry fees not supplied are left missing. Aggregate rates still include all recorded rooms with two advancing teams.

## Conditional advancement
Draft 25 has a confirmed winner but unresolved second and third place. Store both reported slots, snapshot totals and adjustment expression, with pending ranks and advances blank in the confirmed fields. The cutoff is unknown; its lower bound is tracked separately. Player/slot/round/roster rate denominators exclude pending outcomes and retain known/pending counts; confirmed portfolio results remain included. Draft 25 slot 1 Week 14 snapshot is explicitly pending adjustment. Missing headshot logos are not counted as rookie indicators.

Draft 29 extends conditional handling to the portfolio entry itself: reported placement and snapshot points retained, final points and advancement unresolved. The user supplied second mover slot 2, but the personal board and pending player ownership identify slot 11 as the provisional candidate against slot 12. Both values are kept. Portfolio and cutoff averages use resolved outcomes and exact totals only.

## Playoff screenshot research
Round 2 (NFL week 15) begins a separate postseason dataset. The user stated 15 portfolio entries; 14 comparison screenshots are captured. Raw records live under `data/raw/2026/playoffs/round_02.json` and `round_02.txt`. Each comparison header records ranking, exact points and displayed winnings. Twenty paired rows preserve the eight scoring lineup slots and twelve bench players, with individual DraftKings scores (including zeros and negatives). Source labels are normalized to established board abbreviations. The builder checks that starters sum to the displayed total and are optimal for the captured roster. Player-week values are deduplicated only when observed scores agree; ESPN scoring is left blank.

The original portfolio draft ID/slot/pick are linked only when all 20 player-position identities match a unique complete archived roster. Thirteen of the fourteen portfolio entries match; one remains unidentified. Opponent draft IDs, draft rounds, ADPs and original slots are always blank. Round 2 participation corroborates Draft 29 reaching the playoffs, but does not independently resolve its previous exact regular-season point adjustment or cutoff. Earlier conditional regular-season records are preserved as originally reported.

Generated tables: `playoffs.csv` (team results, construction, slot scoring), `playoff_matchups.csv` (comparison and portfolio linkage), `playoff_lineups.csv` (all player observations including benches), `playoff_players.csv` (conditional population appearances and starts), `playoff_rounds.csv` (coverage and observed winning thresholds), and `player_weeks.csv` (unique player-week scores). A first-place screenshot is counted as advancing under the user-provided rule; all captured player games are final or no game and PMR is zero, but the contest itself is still marked IN PROGRESS. Payouts are displayed snapshot values, not independently confirmed settled winnings. Opponents are intentionally selected first-place or second-place teams; frequencies are not whole-field conditional advancement probabilities. The next round can use the same raw format and a new metadata file.
