"""Historical positional analysis for Best Ball. Pure data functions; no UI or live projections."""
from __future__ import annotations
from collections import Counter
from pathlib import Path
import pandas as pd

POSITION = ("RB", "WR", "QB", "TE")
GROUPS = ("Core", "QB", "TE")
ROUNDS = tuple(f"R{i}" for i in range(1, 21))
MINIMUM = {"QB":1, "RB":2, "WR":3, "TE":1}
DATA = Path(__file__).resolve().parents[1] / "data" / "tables"
PRIOR_STRENGTH = 8.0
STAT_COLS = ["Rosters", "Resolved", "Successes", "Pending", "Success rate", "Evidence score"]

def overall_pick(slot: int, rnd: int) -> int:
    if not 1 <= slot <= 12 or not 1 <= rnd <= 20:
        raise ValueError("Slot must be 1–12 and round 1–20.")
    return 12*(rnd-1)+(slot if rnd%2 else 13-slot)

def grouped(pos: str) -> str:
    return "Core" if pos in ("RB","WR") else pos

def counts(path) -> Counter:
    return Counter(path)

def group_path(path) -> tuple:
    return tuple(map(grouped,path))

def premium_rounds(path, pos):
    return tuple(i for i,p in enumerate(path,1) if p==pos)

def goal_tuple(path):
    c=counts(group_path(path))
    return tuple(c[p] for p in GROUPS)

def goal_label(goal):
    return f"{goal[0]} Core · {goal[1]} QB · {goal[2]} TE"

def actual_label(path):
    c=counts(path)
    return f"{c['RB']} RB · {c['WR']} WR · {c['QB']} QB · {c['TE']} TE"

def goal_feasible(prefix, goal):
    """Can the full 20 picks reach a core/QB/TE goal and fill all required slots?"""
    core,qb,te=goal
    if min(goal)<0 or sum(goal)!=20 or qb<1 or te<1:
        return False
    c=counts(prefix)
    return (c["QB"]<=qb and c["TE"]<=te and
            max(c["RB"],MINIMUM["RB"])+max(c["WR"],MINIMUM["WR"])<=core and
            len(prefix)<=20)

def lineup_feasible(prefix):
    if len(prefix)>20 or any(p not in POSITION for p in prefix): return False
    remaining=20-len(prefix); c=counts(prefix)
    return sum(max(n-c[p],0) for p,n in MINIMUM.items())<=remaining

def candidate_feasible(prefix,p,goal=None):
    nextpath=tuple(prefix)+(p,)
    return lineup_feasible(nextpath) and (goal is None or goal_feasible(nextpath,goal))

def prepare_rosters(room: pd.DataFrame, draft: pd.DataFrame) -> pd.DataFrame:
    """Use complete 20-player rosters only. Unknown/pending outcomes preserved."""
    r=room.merge(draft[["draft_id","contest","draft_date"]],on="draft_id",how="left",validate="many_to_one")
    r=r.loc[r.roster_complete.eq(1)].copy()
    assert r[list(ROUNDS)].isin(POSITION).all().all(), "Complete roster has invalid positional sequence"
    r["path"]=list(map(tuple,r[list(ROUNDS)].itertuples(index=False,name=None)))
    r["core_path"]=r.path.map(group_path)
    for p in POSITION:
        assert (r.path.map(lambda path:path.count(p))==r[p]).all()
    r["Core"]=r.RB+r.WR
    r["goal"]=r.path.map(goal_tuple)
    r["goal_label"]=r.goal.map(goal_label)
    r["core_path_label"]=r.core_path.map(lambda x:" ".join("C" if v=="Core" else v for v in x))
    r["QB rounds"]=r.path.map(lambda x:", ".join(map(str,premium_rounds(x,"QB"))))
    r["TE rounds"]=r.path.map(lambda x:", ".join(map(str,premium_rounds(x,"TE"))))
    r["RB/WR split"]=r.RB.astype(str)+" RB / "+r.WR.astype(str)+" WR"
    r["first_outcome"]=r.finish.eq(1).astype(int)
    r["top2_outcome"]=pd.to_numeric(r.advanced,errors="coerce")
    return r.reset_index(drop=True)

def load_archive(data=DATA):
    room=pd.read_csv(data/"room.csv")
    drafts=pd.read_csv(data/"drafts.csv")
    return prepare_rosters(room,drafts)

def filter_contest(r, contest="All contests"):
    return r if contest=="All contests" else r.loc[r.contest.eq(contest)]

def at_slot(r, slot=None):
    return r if slot is None else r.loc[r.slot.eq(slot)]

def outcome_col(objective):
    return "first_outcome" if objective=="Finish 1st" else "top2_outcome"

def base_rate(r, objective="Finish top 2"):
    a=r[outcome_col(objective)].dropna()
    return float(a.mean()) if len(a) else (1/12 if objective=="Finish 1st" else 2/12)

def statistics(r, objective, prior):
    a=r[outcome_col(objective)].dropna()
    n=len(a); wins=int(a.sum())
    return {"Rosters":len(r),"Resolved":n,"Successes":wins,"Pending":len(r)-n,
            "Success rate":wins/n if n else None,
            "Evidence score":(wins+PRIOR_STRENGTH*prior)/(n+PRIOR_STRENGTH) if n else None}

def rank_table(table, mode="Evidence score"):
    if table.empty:return table
    alternate="Success rate" if mode=="Evidence score" else "Evidence score"
    # Keep genuinely successful observed options ahead of groups with no successes.
    ranked=table.assign(_observed_success=table.Successes.gt(0))
    return ranked.sort_values(["_observed_success",mode,"Resolved",alternate,"Successes"],ascending=False,na_position="last",kind="stable").drop(columns="_observed_success").reset_index(drop=True)

def aggregate(r, fields, objective, prior, mode="Evidence score"):
    if not len(r):return pd.DataFrame(columns=[*fields,*STAT_COLS])
    rows=[]
    for keys,sub in r.groupby(fields[0] if len(fields)==1 else fields,sort=False,dropna=False):
        if len(fields)==1:keys=(keys,)
        rows.append(dict(zip(fields,keys))|statistics(sub,objective,prior))
    return rank_table(pd.DataFrame(rows),mode)

def goal_table(r, objective, prior, prefix=(), mode="Evidence score"):
    rows=[]
    for goal,sub in r.groupby("goal",sort=False):
        if not goal_feasible(prefix,goal):continue
        splits=sub.groupby(["RB","WR"]).size().sort_values(ascending=False)
        resolved=sub.loc[sub[outcome_col(objective)].notna()]
        wins=resolved.loc[resolved[outcome_col(objective)].eq(1)]
        winning_splits=wins.groupby(["RB","WR"]).size().sort_values(ascending=False)
        best_split=winning_splits.index[0] if len(winning_splits) else splits.index[0]
        rows.append({"Goal":goal_label(goal),"Core":goal[0],"QB":goal[1],"TE":goal[2],
                     "Example RB/WR split":f"{best_split[0]} RB / {best_split[1]} WR",
                     **statistics(sub,objective,prior)})
    return rank_table(pd.DataFrame(rows,columns=["Goal","Core","QB","TE","Example RB/WR split",*STAT_COLS]),mode)

def goal_subset(r, goal):
    if goal is None:return r
    return r.loc[r.goal.map(lambda g:g==tuple(goal))]

def context_sets(r, prefix, *, premium=False):
    """All comparisons at the same round. Order and count conditions are distinguished."""
    prefix=tuple(prefix); n=len(prefix)
    if not n:return {"All rosters (Round 1)":r}
    gc=group_path(prefix); c=counts(prefix); grouped_c=counts(gc)
    exact=r.loc[r.path.map(lambda p:p[:n]==prefix)]
    core_order=r.loc[r.core_path.map(lambda p:p[:n]==gc)]
    pos_counts=r.loc[r.path.map(lambda p:counts(p[:n])==c)]
    core_counts=r.loc[r.core_path.map(lambda p:counts(p[:n])==grouped_c)]
    if premium:
        return {"Same core/QB/TE order":core_order,"Same core/QB/TE counts":core_counts,"Any order at this round":r}
    return {"Exact position order":exact,"Same core/QB/TE order":core_order,
            "Same RB/WR/QB/TE counts":pos_counts,"Same core/QB/TE counts":core_counts,"Any order at this round":r}

def select_context(context, objective, min_support):
    """Select first supported cohort; if all sparse select the broadest nonempty comparison."""
    col=outcome_col(objective)
    for label,sub in context.items():
        if sub[col].notna().sum()>=min_support:return label,sub
    for label,sub in reversed(list(context.items())):
        if sub[col].notna().any():return label,sub
    return next(iter(context.items()))

def next_table(r, prefix, objective, prior, *, premium=False, goal=None, mode="Evidence score"):
    prefix=tuple(prefix)
    if len(prefix)>=20:return pd.DataFrame()
    labels=GROUPS if premium else POSITION
    pathcol="core_path" if premium else "path"
    rows=[]
    for p in labels:
        sub=r.loc[r[pathcol].map(lambda path:path[len(prefix)]==p)]
        feasible=any(candidate_feasible(prefix,v,goal) for v in ("RB","WR")) if p=="Core" else candidate_feasible(prefix,p,goal)
        rows.append({"Next":p,"Fits your roster":feasible,**statistics(sub,objective,prior)})
    table=rank_table(pd.DataFrame(rows),mode)
    return table.sort_values("Fits your roster",ascending=False,kind="stable").reset_index(drop=True)

def choose_next(r,prefix,objective,prior,min_support=5,*,premium=False,goal=None,mode="Evidence score"):
    contexts=context_sets(r,prefix,premium=premium)
    # If the user is pursuing a target, analyse the compatible historical final goal.
    if goal is not None:contexts={k:goal_subset(v,goal) for k,v in contexts.items()}
    label,sub=select_context(contexts,objective,min_support)
    exact_label=next(iter(contexts))
    return {"used":label,"n":int(sub[outcome_col(objective)].notna().sum()),
            "exact_label":exact_label,
            "exact":next_table(contexts[exact_label],prefix,objective,prior,premium=premium,goal=goal,mode=mode),
            "context":next_table(sub,prefix,objective,prior,premium=premium,goal=goal,mode=mode),
            "contexts":{k:len(v) for k,v in contexts.items()}}

def path_table(r, objective, prior, mode="Evidence score", prefix=()):
    """Observed full core/QB/TE draft paths; no opponent playoff draft order is inferred."""
    if not len(r): return pd.DataFrame(columns=["QB rounds","TE rounds","Goal","Example RB/WR sequence",*STAT_COLS])
    rows=[]
    for corepath,sub in r.groupby("core_path",sort=False):
        wins=sub.loc[sub[outcome_col(objective)].eq(1)]
        choices=wins if len(wins) else sub
        example=choices.path.value_counts().index[0]
        rows.append({"Core/QB/TE path":corepath,"QB rounds":", ".join(map(str,premium_rounds(corepath,"QB"))),
                     "TE rounds":", ".join(map(str,premium_rounds(corepath,"TE"))),"Goal":goal_label(goal_tuple(corepath)),
                     "Example RB/WR sequence":" · ".join(example),
                     "Example draft":str(choices.loc[choices.path.map(lambda p:p==example),"draft_id"].iloc[0]),
                     "Example slot":int(choices.loc[choices.path.map(lambda p:p==example),"slot"].iloc[0]),
                     **statistics(sub,objective,prior)})
    return rank_table(pd.DataFrame(rows),mode)

def goal_context(r,prefix,objective,min_support):
    """Prefer exact core order, then count-equivalent paths; never use inconsistent prefixes as timing evidence."""
    contexts=context_sets(r,prefix,premium=True)
    if len(prefix):contexts={k:v for k,v in contexts.items() if k!="Any order at this round"}
    return select_context(contexts,objective,min_support)

def future_premium_table(r,prefix,objective,prior,goal=None):
    """Observed future QB/TE selections in the matching cohort, conditional on final target if selected."""
    r=goal_subset(r,goal); n=len(prefix); rows=[]
    for rnd in range(n+1,21):
        row={"Round":rnd}
        for p in ("QB","TE"):
            sub=r.loc[r.path.map(lambda path:path[rnd-1]==p)]
            row[p+" picks"]=len(sub)
            row[p+" share"]=len(sub)/len(r) if len(r) else None
            stats=statistics(sub,objective,prior)
            row[p+" resolved"]=stats["Resolved"]
            row[p+" successes"]=stats["Successes"]
            row[p+" success rate"]=stats["Success rate"]
        rows.append(row)
    return pd.DataFrame(rows)

def premium_milestones(r,prefix,objective,prior,goal=None,mode="Evidence score"):
    """Observed timing by ordinal premium pick (QB1, QB2, TE1, etc.)."""
    sub=goal_subset(r,goal)
    current=counts(prefix)
    rows=[]
    for pos in ("QB","TE"):
        for ordinal in range(current[pos]+1,int(sub[pos].max())+1 if len(sub) else 1):
            eligible=sub.loc[sub.path.map(lambda path:len(premium_rounds(path,pos))>=ordinal)]
            groups={}
            for rnd in range(len(prefix)+1,21):
                matches=eligible.loc[eligible.path.map(lambda path:premium_rounds(path,pos)[ordinal-1]==rnd)]
                if len(matches):
                    groups[rnd]=statistics(matches,objective,prior)
            stats=rank_table(pd.DataFrame([{"Premium":f"{pos}{ordinal}","Round":rnd,**v} for rnd,v in groups.items()]),mode)
            if not stats.empty:
                # A single best historically successful observation per ordinal, or an explicitly zero-win example.
                rows.append(stats.iloc[0].to_dict())
    return pd.DataFrame(rows,columns=["Premium","Round",*STAT_COLS])

def observed_examples(r, objective, prior, mode="Evidence score", prefix=(), limit=3):
    """Rank final goals then return one supported historical premium path per goal."""
    goals=goal_table(r,objective,prior,prefix,mode)
    result=[]
    for _,g in goals.loc[goals.Successes.gt(0)].head(limit).iterrows():
        goal=(int(g.Core),int(g.QB),int(g.TE))
        paths=path_table(goal_subset(r,goal),objective,prior,mode)
        if len(paths):
            result.append((g,paths.iloc[0]))
    return result
