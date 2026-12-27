"""Build reproducible CSV tables from the raw draft records. No network required."""
from __future__ import annotations
import csv
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "tables"
POSITIONS = ("QB", "RB", "WR", "TE")
# Source-board labels are retained. Canonical aliases can be extended without modifying source data.
ALIASES = {
    # Full names confirmed by Draft 43 personal roster.
    ("J. Waddle", "WR"): "Jaylen Waddle", ("G. Holani", "RB"): "George Holani",
    # Full name confirmed by Draft 42 personal roster.
    ("A. Brown", "WR"): "A.J. Brown",
    # Full names confirmed by Draft 41 personal roster.
    ("S. McGowan", "RB"): "Seth McGowan", ("N. Harris", "RB"): "Najee Harris",
    ("K. Walker III", "RB"): "Kenneth Walker III",
    # Full names confirmed by Draft 40 personal roster.
    ("J. Brooks", "RB"): "Jonathon Brooks", ("J. Blue", "RB"): "Jaydon Blue",
    ("Ka. Johnson", "RB"): "K. Johnson",
    # Full name confirmed by Draft 39 personal roster.
    ("D. Swift", "RB"): "D'Andre Swift",
    # Full names confirmed by Draft 38 personal roster.
    ("H. Henry", "TE"): "Hunter Henry", ("D. Waller", "TE"): "Darren Waller",
    ("J. Dotson", "WR"): "Jahan Dotson", ("T. Thornton", "WR"): "Tyquan Thornton",
    # Draft 37 personal roster names and same-team Hurst label variant.
    ("R. Rice", "WR"): "Rashee Rice", ("K. Pitts Sr.", "TE"): "Kyle Pitts Sr.",
    ("T. Hurst III", "WR"): "Ted Hurst III", ("T. Hurst", "WR"): "Ted Hurst III",
    # Full names confirmed by Draft 34 personal roster.
    ("B. Tuten", "RB"): "Bhayshul Tuten", ("C. Douglas", "WR"): "Caleb Douglas",
    ("K. Allen", "QB"): "Kyle Allen",
    # Full name confirmed by Draft 32 personal roster.
    ("K. Bourne", "WR"): "Kendrick Bourne",
    # Full names confirmed by Draft 31 personal roster.
    ("M. Pittman Jr.", "WR"): "Michael Pittman Jr.", ("A. Rodgers", "QB"): "Aaron Rodgers",
    ("C. Kupp", "WR"): "Cooper Kupp", ("A. Iosivas", "WR"): "Andrei Iosivas",
    # Full name confirmed by Draft 30 personal roster.
    ("J. Jefferson", "WR"): "Justin Jefferson",
    # Full names confirmed by Draft 29 personal roster.
    ("T. Tagovailoa", "QB"): "Tua Tagovailoa", ("J. Nailor", "WR"): "Jalen Nailor",
    # Full name confirmed by Draft 28 personal roster.
    ("R. Dowdle", "RB"): "Rico Dowdle",
    # Full names confirmed by Draft 25 personal roster.
    ("J. Brissett", "QB"): "Jacoby Brissett",
    # Full names confirmed by the Draft 24 personal roster.
    ("B. Thomas Jr.", "WR"): "Brian Thomas Jr.", ("D. Metcalf", "WR"): "DK Metcalf",
    ("K. Raymond", "WR"): "Kalif Raymond",
    # Full names confirmed by the Draft 23 personal roster.
    ("J. Cook III", "RB"): "James Cook III", ("T. Etienne Jr.", "RB"): "Travis Etienne Jr.",
    ("R. Odunze", "WR"): "Rome Odunze", ("D. Watson", "QB"): "Deshaun Watson",
    # Full names confirmed by the Draft 22 personal roster.
    ("D. Maye", "QB"): "Drake Maye", ("M. Evans", "WR"): "Mike Evans",
    ("J. Sturdivant", "WR"): "J. Michael Sturdivant",
    # Full names confirmed by the Draft 21 personal roster.
    ("M. Willis", "QB"): "Malik Willis", ("T. Hockenson", "TE"): "T.J. Hockenson",
    # Full names confirmed by the Draft 20 personal roster.
    ("J. Chase", "WR"): "Ja'Marr Chase", ("T. Pollard", "RB"): "Tony Pollard",
    ("T. Shough", "QB"): "Tyler Shough", ("B. Aiyuk", "WR"): "Brandon Aiyuk",
    ("C. Bell", "WR"): "Chris Bell",
    ("M. Golden", "WR"): "Matthew Golden", ("J. Gibbs", "RB"): "Jahmyr Gibbs",
    ("P. Nacua", "WR"): "Puka Nacua", ("O. Hampton", "RB"): "Omarion Hampton",
    ("C. Olave", "WR"): "Chris Olave", ("C. Loveland", "TE"): "Colston Loveland",
    ("J. Price", "RB"): "Jadarian Price", ("R. Harvey", "RB"): "RJ Harvey",
    ("D. Prescott", "QB"): "Dak Prescott", ("M. Stafford", "QB"): "Matthew Stafford",
    ("R. Pearsall", "WR"): "Ricky Pearsall", ("J. Ferguson", "TE"): "Jake Ferguson",
    ("B. Young", "QB"): "Bryce Young", ("I. TeSlaa", "WR"): "Isaac TeSlaa",
    ("T. Dell", "WR"): "Tank Dell", ("E. Stowers", "TE"): "Eli Stowers",
    ("E. Johnson", "RB"): "Emmett Johnson", ("D. Claiborne", "RB"): "Demond Claiborne",
    ("K. Coleman", "WR"): "Keon Coleman", ("O. Gordon II", "RB"): "Ollie Gordon II",
    ("C. Claypool", "WR"): "Chase Claypool", ("C. Lamb", "WR"): "CeeDee Lamb",
    ("J. Smith-Njigba", "WR"): "Jaxon Smith-Njigba", ("C. Brown", "RB"): "Chase Brown",
    ("N. Collins", "WR"): "Nico Collins", ("J. Williams", "RB"): "Javonte Williams",
    ("J. Williams", "WR"): "Jameson Williams", ("J. Hurts", "QB"): "Jalen Hurts",
    ("M. Lemon", "WR"): "Makai Lemon", ("J. Warren", "RB"): "Jaylen Warren",
    ("B. Corum", "RB"): "Blake Corum", ("J. Downs", "WR"): "Josh Downs",
    ("D. Goedert", "TE"): "Dallas Goedert", ("C. Stroud", "QB"): "C.J. Stroud",
    ("I. Pacheco", "RB"): "Isiah Pacheco", ("J. Johnson", "TE"): "Juwan Johnson",
    ("G. Smith", "QB"): "Geno Smith", ("N. Singleton", "RB"): "Nicholas Singleton",
    ("C. Parkinson", "TE"): "Colby Parkinson", ("A. Mitchell", "WR"): "Adonai Mitchell",
    ("M. Fields", "WR"): "Malachi Fields", ("H. Brown", "WR"): "Hollywood Brown",
    ("D. Achane", "RB"): "De'Von Achane", ("E. Egbuka", "WR"): "Emeka Egbuka",
    ("T. Higgins", "WR"): "Tee Higgins", ("C. Watson", "WR"): "Christian Watson",
    ("C. Tate", "WR"): "Carnell Tate", ("H. Fannin Jr.", "TE"): "Harold Fannin Jr.",
    ("K. Monangai", "RB"): "Kyle Monangai", ("B. Purdy", "QB"): "Brock Purdy",
    ("B. Mayfield", "QB"): "Baker Mayfield", ("J. Coker", "WR"): "Jalen Coker",
    ("C. Ward", "QB"): "Cam Ward", ("B. Strange", "TE"): "Brenton Strange",
    ("T. Allgeier", "RB"): "Tyler Allgeier", ("E. Wilson", "RB"): "Emanuel Wilson",
    ("C. Kirk", "WR"): "Christian Kirk", ("D. Wicks", "WR"): "Dontayvion Wicks",
    ("J. Hill", "RB"): "Justice Hill", ("C. Kmet", "TE"): "Cole Kmet",
    ("Z. Thomas", "WR"): "Zavion Thomas",
    # Full names confirmed by the Draft 2 personal roster screenshot.
    ("J. Taylor", "RB"): "Jonathan Taylor", ("J. Jacobs", "RB"): "Josh Jacobs",
    ("L. McConkey", "WR"): "Ladd McConkey", ("C. Williams", "QB"): "Caleb Williams",
    ("C. Sutton", "WR"): "Courtland Sutton", ("J. Love", "QB"): "Jordan Love",
    ("J. Reed", "WR"): "Jayden Reed", ("O. Gadsden II", "TE"): "Oronde Gadsden II",
    ("W. Marks", "RB"): "Woody Marks", ("O. Cooper Jr.", "WR"): "Omar Cooper Jr.",
    ("B. Allen", "RB"): "Braelon Allen", ("G. Bernard", "WR"): "Germie Bernard",
    ("K. Black", "RB"): "Kaelon Black", ("C. Brazzell II", "WR"): "Chris Brazzell II",
    # Expanded from the Draft 3 personal roster.
    ("M. Nabers", "WR"): "Malik Nabers", ("B. Hall", "RB"): "Breece Hall",
    ("T. McMillan", "WR"): "Tetairoa McMillan", ("J. Tyson", "WR"): "Jordyn Tyson",
    ("S. LaPorta", "TE"): "Sam LaPorta", ("B. Nix", "QB"): "Bo Nix",
    ("Z. Charbonnet", "RB"): "Zach Charbonnet", ("K. Sadiq", "TE"): "Kenyon Sadiq",
    ("J. Jennings", "WR"): "Jauan Jennings", ("J. Coleman", "RB"): "Jonah Coleman",
    ("R. Flournoy", "WR"): "Ryan Flournoy", ("T. Horton", "WR"): "Tory Horton",
    ("D. Allar", "QB"): "Drew Allar",
    # Draft 4 personal roster aliases.
    ("J. Dart", "QB"): "Jaxson Dart", ("C. Skattebo", "RB"): "Cam Skattebo",
    ("T. Henderson", "RB"): "TreVeyon Henderson", ("M. Washington", "WR"): "Malik Washington",
    ("G. Helm", "TE"): "Gunnar Helm", ("S. Williams", "WR"): "Savion Williams",
    # Draft 5 personal roster screenshot.
    ("C. McCaffrey", "RB"): "Christian McCaffrey", ("B. Irving", "RB"): "Bucky Irving",
    ("J. Burrow", "QB"): "Joe Burrow", ("T. Kraft", "TE"): "Tucker Kraft",
    ("K. Shakir", "WR"): "Khalil Shakir", ("R. White", "RB"): "Rachaad White",
    ("B. Robinson Jr.", "RB"): "Brian Robinson Jr.", ("S. Sanders", "QB"): "Shedeur Sanders",
    ("E. Ayomanor", "WR"): "Elic Ayomanor",
    # Draft 7 personal roster screenshot.
    ("G. Wilson", "WR"): "Garrett Wilson", ("P. Mahomes", "QB"): "Patrick Mahomes",
    ("G. Kittle", "TE"): "George Kittle", ("J. Dobbins", "RB"): "J.K. Dobbins",
    ("J. McMillan", "WR"): "Jalen McMillan", ("R. Shaheed", "WR"): "Rashid Shaheed",
    ("E. Engram", "TE"): "Evan Engram", ("M. Benson", "WR"): "Malik Benson",
    # Draft 8 personal roster and notes.
    ("B. Robinson", "RB"): "Bijan Robinson", ("G. Pickens", "WR"): "George Pickens",
    ("J. Endries", "TE"): "Jack Endries", ("J. Joly", "TE"): "Justin Joly",
    ("I. Likely", "TE"): "Isaiah Likely",
    # Draft 9 personal roster.
    ("B. Bowers", "TE"): "Brock Bowers", ("D. Smith", "WR"): "DeVonta Smith",
    ("Q. Judkins", "RB"): "Quinshon Judkins", ("J. Herbert", "QB"): "Justin Herbert",
    ("T. Bigsby", "RB"): "Tank Bigsby", ("K. Boutte", "WR"): "Kayshon Boutte",
    ("C. Brooks", "RB"): "Chris Brooks",
    # Draft 10 personal roster. Position distinguishes players sharing board initials.
    ("J. Love", "RB"): "Jeremiyah Love", ("D. Adams", "WR"): "Davante Adams",
    ("T. Warren", "TE"): "Tyler Warren", ("J. Addison", "WR"): "Jordan Addison",
    ("J. Goff", "QB"): "Jared Goff", ("D. Sampson", "RB"): "Dylan Sampson",
    ("K. Allen", "RB"): "Kaytron Allen", ("M. Washington", "RB"): "Mike Washington Jr.",
    ("F. Mendoza", "QB"): "Fernando Mendoza",
    # Draft 11 personal roster.
    ("A. St. Brown", "WR"): "Amon-Ra St. Brown", ("D. Henry", "RB"): "Derrick Henry",
    ("J. Daniels", "QB"): "Jayden Daniels", ("J. Noel", "WR"): "Jaylin Noel",
    ("D. Mooney", "WR"): "Darnell Mooney", ("J. Sanders", "TE"): "Ja'Tavion Sanders",
    # Draft 12 personal roster.
    ("A. Pierce", "WR"): "Alec Pierce", ("C. Rodriguez Jr.", "RB"): "Chris Rodriguez Jr.",
    ("T. Tracy Jr.", "RB"): "Tyrone Tracy Jr.", ("T. Harris", "WR"): "Tre' Harris",
    ("P. Bryant", "WR"): "Pat Bryant", ("D. Washington", "TE"): "Darnell Washington",
    # Draft 13 personal roster.
    ("T. McBride", "TE"): "Trey McBride", ("M. Harrison Jr.", "WR"): "Marvin Harrison Jr.",
    ("C. Hubbard", "RB"): "Chuba Hubbard", ("T. Lawrence", "QB"): "Trevor Lawrence",
    ("D. Giddens", "RB"): "DJ Giddens",
    # Draft 14 personal roster.
    ("S. Barkley", "RB"): "Saquon Barkley", ("A. Jeanty", "RB"): "Ashton Jeanty",
    ("Z. Flowers", "WR"): "Zay Flowers", ("L. Jackson", "QB"): "Lamar Jackson",
    ("J. Mason", "RB"): "Jordan Mason", ("D. Jones", "QB"): "Daniel Jones",
    ("D. Schultz", "TE"): "Dalton Schultz", ("C. Otton", "TE"): "Cade Otton",
    ("C. Ridley", "WR"): "Calvin Ridley", ("R. Bateman", "WR"): "Rashod Bateman",
    # Draft 15 portfolio roster.
    ("R. Stevenson", "RB"): "Rhamondre Stevenson", ("K. Concepcion", "WR"): "KC Concepcion",
    ("D. Samuel Sr.", "WR"): "Deebo Samuel Sr.",
    # Draft 16 personal roster.
    ("T. McLaurin", "WR"): "Terry McLaurin", ("S. Darnold", "QB"): "Sam Darnold",
    ("D. Boston", "WR"): "Denzel Boston", ("K. Cousins", "QB"): "Kirk Cousins",
    ("D. Neal", "RB"): "Devin Neal",
    # Draft 17 personal roster. Keep singleton variants under one identity.
    ("K. Murray", "QB"): "Kyler Murray", ("J. Higgins", "WR"): "Jayden Higgins",
    ("A. Williams", "WR"): "Antonio Williams", ("Z. Branch", "WR"): "Zachariah Branch",
    ("Nick Singleton", "RB"): "Nicholas Singleton", ("C. Allen", "WR"): "Cyrus Allen",
    # Draft 18 personal roster.
    ("D. London", "WR"): "Drake London", ("X. Worthy", "WR"): "Xavier Worthy",
    ("E. Sarratt", "WR"): "Elijah Sarratt", ("D. Vele", "WR"): "Devaughn Vele",
    # Draft 19 personal roster.
    ("R. Davis", "RB"): "Ray Davis", ("M. Gesicki", "TE"): "Mike Gesicki",
}
def canonical(name, pos):
    return ALIASES.get((name, pos), name)
def key(name, pos):
    # Exact normalized name and position; unresolved abbreviated labels remain distinct.
    return pos + ":" + re.sub(r"[^a-z0-9]", "", name.lower())
def write(name, rows, fields=None):
    OUT.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0]) if rows else []
    with (OUT / (name + ".csv")).open("w", newline="", encoding="utf-8") as fp:
        writer = csv.DictWriter(fp, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

def summarize_weeks(points, ranks):
    if not points:
        return dict(weeks_recorded=0, weeks_first=None, weeks_second=None, weeks_bottom3=None,
                    weeks_below10=None, low_week_points=None, worst_week_rank=None,
                    points_in_worst_rank_week=None, rounded_week_sum=None)
    known_ranks = [r for r in ranks if r is not None]
    worst = max(known_ranks) if known_ranks else None
    return dict(weeks_recorded=len(points), weeks_first=known_ranks.count(1) if known_ranks else None,
                weeks_second=known_ranks.count(2) if known_ranks else None,
                weeks_bottom3=sum(r>=10 for r in known_ranks) if known_ranks else None,
                weeks_below10=sum(r>10 for r in known_ranks) if known_ranks else None,
                low_week_points=min(points), worst_week_rank=worst,
                points_in_worst_rank_week=min(p for p,r in zip(points,ranks) if r==worst) if worst is not None else None,
                rounded_week_sum=sum(points))

def weekly_observations(s):
    """Preserve both ordered weekly snapshots and explicitly dated sparse observations."""
    points=s.get("weekly_points",[]); ranks=s.get("weekly_ranks",[])
    assert len(points)==len(ranks) and len(points)<=14
    assert len(points) in (0,14) or s.get("weekly_alignment_status")
    records={week:dict(nfl_week=week,points_reported=pts,weekly_rank=rk,precision="rounded down (snapshot)",
                       alignment_status=s.get("weekly_alignment_status","reported in week order"),
                       score_status="pending adjustment" if s.get("pending_adjustment",{}).get("nfl_week")==week else "reported")
             for week,(pts,rk) in enumerate(zip(points,ranks),1)}
    for obs in s.get("weekly_observations",[]):
        week=obs["nfl_week"]
        assert 1<=week<=14 and week not in records, (week,"duplicate weekly observation")
        records[week]=dict(nfl_week=week,points_reported=obs["points_reported"],weekly_rank=obs.get("weekly_rank"),
                           precision=obs.get("precision","whole points as reported"),
                           alignment_status=obs.get("alignment_status","explicit week"),score_status=obs.get("score_status","reported"))
    return dict(sorted(records.items()))

def build():
    drafts=[]; rooms=[]; picks=[]; weeks=[]; notes=[]; unknown=[]; issues=[]; bye_exposure=[]
    paths=sorted(RAW.glob("*/draft_*.json"))
    # Use the earliest documented full season bye map as a retrospective schedule reference.
    # Later draft-specific maps override it only for that draft, and every field carries provenance.
    season_bye={}
    for path in paths:
        item=json.loads(path.read_text())
        if len(item.get("team_byes",{}))==32:
            season_bye.setdefault(item["season"], (item["team_byes"],f"{item['season']}-{item['draft_id']:03d}"))
    byes_by_draft={}
    for path in paths:
        d=json.loads(path.read_text()); did=f"{d['season']}-{d['draft_id']:03d}"
        byes,bye_source=(d["team_byes"],did) if len(d.get("team_byes",{}))==32 else season_bye.get(d["season"],({},None))
        byes_by_draft[did]=byes
        board=[row.split(";") for row in path.with_name(path.stem+"_board.txt").read_text().splitlines() if row.strip()]
        assert len(board)==20 and all(len(row)==12 for row in board), did
        actual_missing={(rnd-1)*12+(slot if rnd%2 else 13-slot) for rnd,row in enumerate(board,1) for slot,cell in enumerate(row,1) if cell=="MISSING"}
        assert actual_missing==set(d.get("missing_picks",[])),(did,actual_missing)
        score={s["slot"]:s for s in d["scores"]}
        known={d["winner_slot_reported"]:1,d["second_slot_reported"]:2,d["my_slot"]:d["my_final_rank"]}
        if d.get("third_slot"):
            known[d["third_slot"]]=3
            if d["third_slot"] not in score:
                score[d["third_slot"]]={"slot":d["third_slot"],"total":d.get("third_points")}
        # Explicit additional final ranks (e.g., fifth place) remain distinct from
        # prior standings and from potentially conflicting weekly-heading labels.
        for slot,s in score.items():
            if slot not in known and s.get("rank_reported") is not None:
                known[slot]=s["rank_reported"]
        if d.get("third_points") is not None and not d.get("third_slot"):
            unknown.append(dict(draft_id=did,rank=3,total_points=d["third_points"],slot=None,username=None))
        pending_slots={d["second_slot_reported"],d["third_slot"]} if d.get("pending_second_third") else set()
        cutoff=None if pending_slots else score.get(d["second_slot_reported"],{}).get("total")
        my=score.get(d["my_slot"],{})
        my_pending=d["my_slot"] in pending_slots
        my_total=None if my.get("total_status")=="pending adjustment" else my.get("total")
        my_observations=weekly_observations(my)
        drafts.append(dict(draft_id=did,season=d["season"],draft_number=d["draft_id"],draft_date=d["draft_date"],
                           drafter=d.get("drafter","Brandon"),drafter_status="reported" if d.get("drafter") else "assumed default",
                           contest=d.get("contest"),month=int(d["draft_date"][5:7]),picks_captured=240-len(actual_missing),board_complete=int(not actual_missing),entry_fee=d.get("entry_fee"),my_slot=d["my_slot"],
                           my_rank=d["my_final_rank"],my_rank_status=d.get("my_rank_status","reported"),my_advanced=None if my_pending else int(d["my_final_rank"]<=2),my_reported_advanced=int(d["my_final_rank"]<=2),
                           winner_slot=d["winner_slot_reported"],second_slot=d["second_slot_reported"],second_slot_source_text=d.get("second_slot_source_text",d["second_slot_reported"]),
                           third_slot=d.get("third_slot"),third_points=d.get("third_points"),
                           second_slot_status=d.get("second_slot_status","reported"),third_slot_status=d.get("third_slot_status","unknown" if not d.get("third_slot") else "reported"),
                           pending_second_third=int(bool(pending_slots)),cutoff_lower_bound=d.get("cutoff_lower_bound"),
                           my_points=my_total,my_reported_points=my.get("total"),my_total_status=my.get("total_status","reported") if my.get("total") is not None else "unknown",my_ppg=round(my_total/14,4) if my_total is not None else None,
                           cutoff_points=cutoff,cutoff_ppg=round(cutoff/14,4) if cutoff is not None else None,
                           gap_to_cutoff=round(my_total-cutoff,2) if cutoff is not None and my_total is not None else None,
                           **summarize_weeks([o["points_reported"] for o in my_observations.values()],[o["weekly_rank"] for o in my_observations.values()]),
                           additional_list_raw=d.get("additional_list_raw","")))
        for s,note in enumerate(d.get("notes",[]),1):
            notes.append(dict(draft_id=did,note_number=s,category=note["category"],subject=note["subject"],observation=note["text"],status="user observation"))
        for q in d.get("quality_notes",[]): issues.append(dict(draft_id=did,issue=q))
        for slot in range(1,13):
            roster=[]; counts=Counter()
            for rnd,row in enumerate(board,1):
                if row[slot-1]=="MISSING":
                    continue
                name,pos,team,*logo=row[slot-1].split("|")
                assert pos in POSITIONS
                counts[pos]+=1
                roster.append(dict(draft_id=did,slot=slot,room_board_complete=int(not actual_missing),round=rnd,overall_pick=(rnd-1)*12+(slot if rnd%2 else 13-slot),
                                   board_name=name,player=canonical(name,pos),player_key=key(canonical(name,pos),pos),
                                   position=pos,nfl_team=team,bye_week=byes.get(team),bye_source=bye_source if team in byes else None,rookie_logo=int(logo[0]) if logo else 0,
                                   position_number=counts[pos],draft_day_tier=None,
                                   draft_day_adp=d["my_adp"][rnd-1] if slot==d["my_slot"] else None))
            assert [counts[p] for p in POSITIONS]==d["reported_roster_counts"][slot-1],(did,slot,counts)
            s=score.get(slot,{}); reported_finish=known.get(slot)
            pending=slot in pending_slots
            finish=None if pending else reported_finish
            # Conditional second/third outcomes are retained separately from confirmed labels.
            advanced=None if pending else int(slot in (d["winner_slot_reported"],d["second_slot_reported"]))
            qp=0; qrb=0
            for p in roster:
                p["finish"]=finish; p["reported_finish"]=reported_finish; p["advanced"]=advanced; p["outcome_pending"]=int(pending)
                p["qb_pass_stack_pairs"]=sum(x["position"] in ("WR","TE") and x["nfl_team"]==p["nfl_team"] for x in roster) if p["position"]=="QB" else 0
                p["qb_rb_pairs"]=sum(x["position"]=="RB" and x["nfl_team"]==p["nfl_team"] for x in roster) if p["position"]=="QB" else 0
                qp+=p["qb_pass_stack_pairs"];qrb+=p["qb_rb_pairs"]
            picks.extend(roster)
            observations=weekly_observations(s)
            for obs in observations.values():
                weeks.append(dict(draft_id=did,slot=slot,**obs))
            points=[obs["points_reported"] for obs in observations.values()]
            ranks=[obs["weekly_rank"] for obs in observations.values()]
            if byes:
                for week in range(1,15):
                    bp=[p for p in roster if p["bye_week"]==week]
                    bye_exposure.append(dict(draft_id=did,slot=slot,nfl_week=week,bye_source=bye_source,
                                             nfl_teams_on_bye=sum(b==week for b in byes.values()),roster_players_on_bye=len(bp),
                                             **{f"{p.lower()}_on_bye":sum(x["position"]==p for x in bp) for p in POSITIONS},
                                             players_with_unknown_bye=sum(x["bye_week"] is None for x in roster),
                                             points_reported=observations.get(week,{}).get("points_reported"),
                                             weekly_rank=observations.get(week,{}).get("weekly_rank"),advanced=advanced))
            summary=summarize_weeks(points,ranks); reported_total=s.get("total")
            total=None if s.get("total_status")=="pending adjustment" else reported_total
            diff=round(total-summary["rounded_week_sum"],2) if total is not None and len(points)==14 else None
            if diff is not None and (diff < 0 or diff >= len(points)):
                issues.append(dict(draft_id=did,issue=f"Slot {slot}: final total minus floor-rounded weekly snapshot sum = {diff:+.2f}; outside the usual 0 to less than {len(points)} point flooring-only interval. Snapshot timing or later corrections may explain it; preserve both."))
            room=dict(draft_id=did,slot=slot,username=d["users"][slot-1],finish=finish,reported_finish=reported_finish,outcome_pending=int(pending),
                      rank_weekly_heading=s.get("rank_in_weekly_heading"),advanced=advanced,
                      rank_status="conditional—pending score adjustment" if pending else d.get("my_rank_status","reported") if slot==d["my_slot"] and d.get("my_rank_status") else d.get("third_slot_status","reported") if finish==3 else "label conflict—provisional" if slot in (d["winner_slot_reported"],d["second_slot_reported"]) and s.get("rank_in_weekly_heading")!=finish and s.get("rank_in_weekly_heading") is not None else ("reported" if finish is not None else "unknown"),
                      is_mine=int(slot==d["my_slot"]),portfolio_drafter=d.get("drafter","Brandon") if slot==d["my_slot"] else None,picks_captured=len(roster),roster_complete=int(len(roster)==20),reported_total_points=reported_total,total_status=s.get("total_status","reported") if reported_total is not None else "unknown",total_points=total,ppg=round(total/14,4) if total is not None else None,
                      **{p:counts[p] for p in POSITIONS},rookies=sum(p["rookie_logo"] for p in roster),qb_pass_stack_pairs=qp,qb_rb_pairs=qrb,
                      **{f"first_{p.lower()}_round":next((x["round"] for x in roster if x["position"]==p),None) for p in POSITIONS},
                      **{f"R{i}":next((p["position"] for p in roster if p["round"]==i),None) for i in range(1,21)},**summary,total_minus_week_sum=diff)
            rooms.append(room)
    write("drafts",drafts); write("room",rooms);write("picks",picks);write("weeks",weeks);write("notes",notes)
    write("bye_exposure",bye_exposure,["draft_id","slot","nfl_week","bye_source","nfl_teams_on_bye","roster_players_on_bye","qb_on_bye","rb_on_bye","wr_on_bye","te_on_bye","players_with_unknown_bye","points_reported","weekly_rank","advanced"])
    write("unassigned_results",unknown,["draft_id","rank","total_points","slot","username"])
    week_thresholds=[]
    for d in drafts:
        for nfl_week in range(1,15):
            ww=[x for x in weeks if x["draft_id"]==d["draft_id"] and x["nfl_week"]==nfl_week]
            conflicts=[]
            for ix,a in enumerate(ww):
                for b in ww[ix+1:]:
                    if a["weekly_rank"] is None or b["weekly_rank"] is None:
                        continue
                    if (a["weekly_rank"]-b["weekly_rank"])*(a["points_reported"]-b["points_reported"])>0 or (a["weekly_rank"]==b["weekly_rank"] and a["points_reported"]!=b["points_reported"]):
                        conflicts.append(f"slot {a['slot']} ({a['points_reported']} pts, rank {a['weekly_rank']}) vs slot {b['slot']} ({b['points_reported']} pts, rank {b['weekly_rank']})")
            if conflicts:
                issues.append(dict(draft_id=d["draft_id"],issue=f"Week {nfl_week}: reported points and ranks conflict: "+"; ".join(conflicts)+". Both preserved."))
            one=next((x["points_reported"] for x in ww if x["weekly_rank"]==1),None)
            two=next((x["points_reported"] for x in ww if x["weekly_rank"]==2),None)
            week_thresholds.append(dict(draft_id=d["draft_id"],nfl_week=nfl_week,recorded_teams=len(ww),
                                        weekly_first_points=one,weekly_second_points=two,
                                        nfl_teams_on_bye=sum(b==nfl_week for b in byes_by_draft[d["draft_id"]].values()) if byes_by_draft[d["draft_id"]] else None,precision="rounded down (snapshot)"))
    write("week_thresholds",week_thresholds,["draft_id","nfl_week","recorded_teams","weekly_first_points","weekly_second_points","nfl_teams_on_bye","precision"])
    for rank,filename in [(1,"first"),(2,"second"),(3,"third")]:
        write(filename,[r for r in rooms if r["finish"]==rank],list(rooms[0]))
    # Load postseason only after regular-season identities and ownership are known.
    try:
        from .build_playoffs import build_playoffs
    except ImportError:
        from build_playoffs import build_playoffs
    build_playoffs(RAW,drafts,picks,canonical,key,write,issues)
    write("data_issues",issues)
    # Exposure denominator includes all 12 rosters, not only advancing teams.
    dist=[]
    for pk in sorted({p["player_key"] for p in picks}):
        sel=[p for p in picks if p["player_key"]==pk]; top=[p for p in sel if p["advanced"]]
        known_sel=[p for p in sel if p["advanced"] is not None]
        complete=[p for p in sel if p["room_board_complete"]]
        complete_known=[p for p in complete if p["advanced"] is not None]
        complete_top=[p for p in complete if p["advanced"]]
        dist.append(dict(player_key=pk,player=sel[0]["player"],position=sel[0]["position"],selected=len(sel),
                         first=sum(p["finish"]==1 for p in sel),second=sum(p["finish"]==2 for p in sel),
                         top2=len(top),third=sum(p["finish"]==3 for p in sel),known_outcomes=len(known_sel),pending_outcomes=len(sel)-len(known_sel),advance_rate=round(len(top)/len(known_sel),6) if known_sel else None,complete_room_selected=len(complete),complete_room_known_outcomes=len(complete_known),complete_room_top2=len(complete_top),advance_rate_complete_rooms=round(len(complete_top)/len(complete_known),6) if complete_known else None,
                         **{f"top2_rounds_{lo}_{lo+3}":sum(lo<=p["round"]<=lo+3 for p in top) for lo in (1,5,9,13,17)}))
    write("player_dist",dist)
    slot_stats=[]
    for slot in range(1,13):
        rr=[r for r in rooms if r["slot"]==slot]; mine=[r for r in rr if r["is_mine"]]
        known_rr=[r for r in rr if r["advanced"] is not None]
        slot_stats.append(dict(slot=slot,rooms=len(rr),known_outcomes=len(known_rr),pending_outcomes=len(rr)-len(known_rr),first=sum(r["finish"]==1 for r in rr),
                               second=sum(r["finish"]==2 for r in rr),top2=sum(r["advanced"] for r in known_rr),
                               advance_rate=sum(r["advanced"] for r in known_rr)/len(known_rr) if known_rr else None,
                               third_known=sum(r["finish"]==3 for r in rr),my_entries=len(mine),
                               my_top2=sum(r["advanced"] for r in mine if r["advanced"] is not None)))
    write("slot_stats",slot_stats)
    rd_stats=[]
    for rnd in range(1,21):
        for pos in POSITIONS:
            pp=[p for p in picks if p["round"]==rnd and p["position"]==pos]
            known_pp=[p for p in pp if p["advanced"] is not None]
            rd_stats.append(dict(round=rnd,position=pos,selected=len(pp),known_outcomes=len(known_pp),pending_outcomes=len(pp)-len(known_pp),first=sum(p["finish"]==1 for p in pp),
                                 second=sum(p["finish"]==2 for p in pp),top2=sum(p["advanced"] for p in known_pp),
                                 third_known=sum(p["finish"]==3 for p in pp),
                                 advance_rate=sum(p["advanced"] for p in known_pp)/len(known_pp) if known_pp else None))
    write("round_stats",rd_stats)
    structures=[]
    full_rosters=[r for r in rooms if r["roster_complete"]]
    for construct in sorted({tuple(r[p] for p in POSITIONS) for r in full_rosters}):
        rr=[r for r in full_rosters if tuple(r[p] for p in POSITIONS)==construct]
        known_rr=[r for r in rr if r["advanced"] is not None]
        structures.append(dict(**dict(zip(POSITIONS,construct)),rosters=len(rr),known_outcomes=len(known_rr),pending_outcomes=len(rr)-len(known_rr),top2=sum(r["advanced"] for r in known_rr),
                               advance_rate=sum(r["advanced"] for r in known_rr)/len(known_rr) if known_rr else None,third_known=sum(r["finish"]==3 for r in rr)))
    write("structures",structures)
    timing=[]
    for month in sorted({d["month"] for d in drafts}):
        dd=[d for d in drafts if d["month"]==month]
        my_scores=[d["my_points"] for d in dd if d["my_points"] is not None]
        cutoff=[d["cutoff_points"] for d in dd if d["cutoff_points"] is not None]
        known_adv=[d["my_advanced"] for d in dd if d["my_advanced"] is not None]
        timing.append(dict(month=month,drafts=len(dd),known_outcomes=len(known_adv),pending_outcomes=len(dd)-len(known_adv),my_top2=sum(known_adv),
                           my_advance_rate=sum(known_adv)/len(known_adv) if known_adv else None,
                           scored_entries=len(my_scores),mean_my_points=sum(my_scores)/len(my_scores) if my_scores else None,
                           known_cutoffs=len(cutoff),mean_cutoff=sum(cutoff)/len(cutoff) if cutoff else None))
    write("timing",timing)
    print(f"Built {len(drafts)} drafts, {len(rooms)} rosters, {len(picks)} picks, {len(weeks)} weekly results, {len(notes)} notes.")
    return drafts, rooms, picks, weeks

if __name__=="__main__":
    build()
