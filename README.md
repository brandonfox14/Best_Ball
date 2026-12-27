# Best Ball

A locally run Streamlit app for exploring the user's historical DraftKings draft archive. This is a fresh project; the original Best_Ball_Draft_Lab remains untouched.

## Run on your Mac

Open Terminal in the **Best Ball** folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run App.py
```

On subsequent launches, activate the environment and run the last command again. The home page is intentionally just **Best Ball**. Streamlit automatically discovers the three pages in the `pages/` directory.

## Pages

- **Team Structures** — Final roster goals grouped as Core (RB + WR), QB, TE, ranked with counts and rates. Also shows the exact RB/WR/TE/QB construction and the RB/WR breakdown of a selected goal.
- **Structures by Draft** — Select a slot (or all slots) and see the three highest-ranked observed goal structures, sample sizes, a representative historical draft path for each, the specific QB/TE rounds and full example sequence. The complete observed path table and premium timing distributions are available below.
- **Draft Assistant** — Select a slot and add a position after each actual pick. Compare what was most successful at that exact snake-draft pick versus the corresponding round across all slots, under the selected prior-position sequence. The assistant retains the exact comparison and labels any broader fallback. The Core/premium tab treats RB + WR as one timing category, while the position tab distinguishes them. Goal structures are recalculated after every pick. You may select a target to limit comparisons and enforce feasible final counts, view conditional future QB/TE timing, undo, or reset.

## Method

The archive records 39 12-team draft rooms, 468 rosters, 9,358 picks, and 1,481 regular-season team-week snapshots. Two incomplete rosters are excluded from positional-sequence research (466 complete). Pending regular-season top-two outcomes remain in the row counts but are excluded from the resolved denominator. Finish first is known even where second/third was conditional. The default target is regular-season top-two advancement; change to first-place finish with the sidebar selector. The two contest types can be filtered separately.

Core = number of RB + WR picks. QB and TE are premiums; the grouping is about timing and roster construction, not interchangeable starter positions. Goals require capacity for the starting roster of one QB, two RBs, three WRs, one TE, plus one RB/WR/TE FLEX. The draft assistant does not select actual players or account for player availability/ADP.

The app always reports raw historical success = observed successes / resolved rosters. The default evidence ranking is (successes + 8 × selected-contest baseline) / (resolved rosters + 8), using eight equivalent prior observations to reduce one-off rankings. It is a descriptive ranking heuristic, not a predictive probability. You can switch to raw success rate. Observed successful groups are ranked ahead of groups with zero historical successes; the leading-goal examples and next-pick headline require at least one observed success. A zero resolved denominator is blank, never zero-success evidence.

The next-pick comparison uses the selected slot and all-slot populations independently. It starts with the exact prior position order, then relaxes to the same core/QB/TE sequence, same exact positional counts, same core/QB/TE counts, and finally the unconditional same-round population if exact samples are sparse. The premium view only uses combined-core sequence and count comparisons before the unconditional same-round pool. The selected minimum applies to the broadening cohort, not each potential next pick. Exact evidence remains visible. For future QB/TE timing and goal path examples, unconditional histories are not treated as continuing the selected core state; use the all-slot scope if the exact slot is sparse. The illustrative path may differ in RB/WR ordering or premium ordering when the matching context is count-based. Such paths are examples, not prescriptions.

Goal rank and path rank are separate: many rosters may share a final goal but few share the exact 20-round core/premium timing. Representative paths may have a very small sample. The full-field regular-season archive supports the positional research; Round 2 screenshots are preserved but **not** mixed into draft-order statistics because the opponents' original draft order is unknown and the playoff comparators are selected winners/runners-up, not a representative full-field sample.

All data comes from one observed NFL season. There are no promises of future performance, and no synthetic or extrapolated draft picks are inserted.

## Edit and extend

- `App.py` — Home.
- `pages/1_Team_Structures.py`, `pages/2_Structures_by_Draft.py`, `pages/3_Draft_Assistant.py` — page logic/layout.
- `src/analysis.py` — independent, testable positional research engine and matching logic.
- `src/ui.py` — shared Streamlit UI.
- `data/raw/2026/` — all original draft board transcriptions, metadata and supplied Round 2 playoff snapshots.
- `data/tables/` — generated CSV data tables, ready to use; source schema in DATA_ARCHIVE.md.
- `src/build_data.py` and `src/build_playoffs.py` — regenerate the data tables from raw sources.
- `tests/` — archive and analysis validation.

After editing raw records, regenerate and validate:

```bash
python src/build_data.py
python -m unittest discover -s tests -v
```

Use **Reload data** in the application sidebar to clear cached CSV data. All analysis reads from the included CSV archive, no web service or API token is required.
