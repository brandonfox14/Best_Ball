"""Historical league-aware research, independent of the Streamlit interface."""
from __future__ import annotations
from collections import Counter
from pathlib import Path
import pandas as pd

POSITION=("RB","WR","QB","TE")
GROUPS=("Core","QB","TE")
ROUNDS=tuple(f"R{i}" for i in range(1,21))
MINIMUM={"QB":1,"RB":2,"WR":3,"TE":1}
DATA=Path(__file__).resolve().parents[1]/"data"/"tables"
OBJECTIVES=["Finish top 2","Finish 1st","Finish 2nd","Finish 3rd"]
METRICS=["League rate","League hit rate","Team rate"]
STAT_COLS=["Rosters","First","Second","Third","Advanced","Resolved","Pending","Successes",
           "Team rate","Leagues","Evaluated leagues","Evaluated teams","League wins",
           "League chances","League rate","Leagues with success","League hit rate"]
DEFAULT_MIN=5

def overall_pick(slot:int,rnd:int)->int:
    if not 1<=slot<=12 or not 1<=rnd<=20:raise ValueError("Slot 1–12 and round 1–20 required")
    return 12*(rnd-1)+(slot if rnd%2 else 13-slot)

def grouped(pos):return "Core" if pos in ("RB","WR") else pos
def counts(path):return Counter(path)
def group_path(path):return tuple(map(grouped,path))
def premium_rounds(path,pos):return tuple(i for i,p in enumerate(path,1) if p==pos)
def goal_tuple(path):
    c=counts(group_path(path));return tuple(c[p] for p in GROUPS)
def exact_tuple(path):
    c=counts(path);return tuple(c[p] for p in POSITION)
def goal_label(goal):
    if len(goal)==4:return f"{goal[0]} RB · {goal[1]} WR · {goal[2]} QB · {goal[3]} TE"
    return f"{goal[0]} Core · {goal[1]} QB · {goal[2]} TE"
def actual_label(path):return goal_label(exact_tuple(path))

def lineup_feasible(prefix):
    return len(prefix)<=20 and all(p in POSITION for p in prefix) and sum(max(n-counts(prefix)[p],0) for p,n in MINIMUM.items())<=20-len(prefix)

def goal_feasible(prefix,goal):
    if len(prefix)>20 or sum(goal)!=20 or min(goal)<0:return False
    c=counts(prefix)
    if len(goal)==4:
        return all(goal[i]>=max(MINIMUM[p],c[p]) for i,p in enumerate(POSITION))
    core,qb,te=goal
    return qb>=max(1,c["QB"]) and te>=max(1,c["TE"]) and core>=max(2,c["RB"])+max(3,c["WR"])

def candidate_feasible(prefix,p,goal=None):
    path=tuple(prefix)+(p,)
    return lineup_feasible(path) and (goal is None or goal_feasible(path,goal))

def load_tables(data=DATA):
    return {n:pd.read_csv(data/f"{n}.csv") for n in ("room","drafts","picks","weeks")}

def prepare_results(room,drafts):
    """All known room results, including incomplete rosters for slot/score reporting."""
    fields=["draft_id","contest","draft_date","board_complete","third_slot","third_slot_status","pending_second_third"]
    r=room.merge(drafts[fields],on="draft_id",how="left",validate="many_to_one")
    r["first_outcome"]=r.finish.eq(1).astype(float)
    r["top2_outcome"]=pd.to_numeric(r.advanced,errors="coerce")
    r["second_outcome"]=r.finish.eq(2).astype(float).mask(r.outcome_pending.eq(1))
    # Third-place identity may be unreported or conditional. An estimated third is
    # shown as reported in counts, not considered a resolved third-place outcome.
    known3=r.third_slot_status.eq("reported") & r.third_slot.notna()
    r["third_outcome"]=r.finish.eq(3).astype(float).where(known3 | r.finish.isin([1,2]))
    r["Core"]=r.RB+r.WR
    return r

def prepare_rosters(room,drafts):
    r=prepare_results(room,drafts)
    r=r.loc[r.roster_complete.eq(1)].copy()
    assert r[list(ROUNDS)].isin(POSITION).all().all()
    r["path"]=list(map(tuple,r[list(ROUNDS)].itertuples(index=False,name=None)))
    r["core_path"]=r.path.map(group_path)
    for p in POSITION:assert (r.path.map(lambda x:x.count(p))==r[p]).all()
    r["goal"]=r.path.map(goal_tuple)
    r["exact_goal"]=r.path.map(exact_tuple)
    r["goal_label"]=r.goal.map(goal_label)
    r["RB/WR split"]=r.RB.astype(str)+" RB / "+r.WR.astype(str)+" WR"
    r["QB rounds"]=r.path.map(lambda x:", ".join(map(str,premium_rounds(x,"QB"))))
    r["TE rounds"]=r.path.map(lambda x:", ".join(map(str,premium_rounds(x,"TE"))))
    return r.reset_index(drop=True)

def load_archive(data=DATA):
    d=load_tables(data);return prepare_rosters(d["room"],d["drafts"])

def filter_contest(r,contest="All contests"):return r if contest=="All contests" else r.loc[r.contest.eq(contest)]
def at_slot(r,slot=None):return r if slot is None else r.loc[r.slot.eq(slot)]
def outcome_col(objective):
    return {"Finish top 2":"top2_outcome","Finish 1st":"first_outcome","Finish 2nd":"second_outcome","Finish 3rd":"third_outcome"}[objective]
def base_rate(r,objective="Finish top 2"):
    v=r[outcome_col(objective)].dropna()
    return float(v.mean()) if len(v) else None

def statistics(r,objective="Finish top 2",prior=None):
    """Capped opportunities per room: sum min(k, matching teams); k=2 for top 2, 1 otherwise.
    Raw team counts are separate. A room with incomplete board or pending member
    outcome is omitted from league-adjusted denominators, not treated as a loss.
    """
    col=outcome_col(objective); cap=2 if objective=="Finish top 2" else 1
    v=r[col].dropna(); n=len(v); successes=int(v.sum())
    if len(r):
        g=r.groupby("draft_id",sort=False).agg(members=(col,"size"),resolved=(col,"count"),wins=(col,"sum"),complete=("board_complete","min"))
        resolved=g.loc[g.members.eq(g.resolved)&g.complete.eq(1)]
        assert (resolved.wins<=resolved.members.clip(upper=cap)).all(),"Duplicate placement in a draft"
        opportunities=int(resolved.members.clip(upper=cap).sum())
        wins=int(resolved.wins.sum())
        hits=int(resolved.wins.gt(0).sum())
        leagues=len(g); eval_leagues=len(resolved); eval_teams=int(resolved.members.sum())
    else:opportunities=wins=hits=leagues=eval_leagues=eval_teams=0
    return {"Rosters":len(r),"First":int(r.finish.eq(1).sum()),"Second":int(r.finish.eq(2).sum()),
            "Third":int(r.finish.eq(3).sum()),"Advanced":int(r.top2_outcome.sum()),"Resolved":n,"Pending":len(r)-n,
            "Successes":successes,"Team rate":successes/n if n else None,"Leagues":leagues,"Evaluated leagues":eval_leagues,
            "Evaluated teams":eval_teams,"League wins":wins,"League chances":opportunities,
            "League rate":wins/opportunities if opportunities else None,"Leagues with success":hits,
            "League hit rate":hits/eval_leagues if eval_leagues else None}

def rank_table(table,mode="League rate",min_support=DEFAULT_MIN):
    if table.empty:return table
    if mode not in METRICS:mode="League rate"
    support="Resolved" if mode=="Team rate" else "Evaluated teams"
    t=table.copy()
    t["Sample"]=t[support].map(lambda n:"Supported" if n>=min_support else f"Small (<{min_support})")
    t["_supported"]=t[support].ge(min_support)
    # Sufficiently sampled groups first, then highest requested percentage.
    return t.sort_values(["_supported",mode,"League chances","Successes","Rosters"],ascending=False,na_position="last",kind="stable").drop(columns="_supported").reset_index(drop=True)

def aggregate(r,fields,objective="Finish top 2",prior=None,mode="League rate",min_support=DEFAULT_MIN):
    rows=[]
    for keys,sub in r.groupby(fields[0] if len(fields)==1 else fields,sort=False,dropna=False):
        if len(fields)==1:keys=(keys,)
        rows.append(dict(zip(fields,keys))|statistics(sub,objective))
    return rank_table(pd.DataFrame(rows,columns=[*fields,*STAT_COLS]),mode,min_support)

def goal_table(r,objective="Finish top 2",prior=None,prefix=(),mode="League rate",*,exact=False,min_support=DEFAULT_MIN):
    rows=[]
    fields=list(POSITION) if exact else list(GROUPS)
    key="exact_goal" if exact else "goal"
    for goal,sub in r.groupby(key,sort=False):
        if not goal_feasible(prefix,goal):continue
        if exact:
            row={"Goal":goal_label(goal),**dict(zip(fields,goal)),"Core":goal[0]+goal[1]}
        else:
            winners=sub.loc[sub[outcome_col(objective)].eq(1)]
            split=(winners if len(winners) else sub).groupby(["RB","WR"]).size().sort_values(ascending=False).index[0]
            row={"Goal":goal_label(goal),**dict(zip(fields,goal)),"Example RB/WR split":f"{split[0]} RB / {split[1]} WR"}
        rows.append(row|statistics(sub,objective))
    cols=["Goal",*fields,"Core" if exact else "Example RB/WR split",*STAT_COLS]
    return rank_table(pd.DataFrame(rows,columns=cols),mode,min_support)

def goal_subset(r,goal):
    if goal is None:return r
    col="exact_goal" if len(goal)==4 else "goal"
    return r.loc[r[col].map(lambda g:g==tuple(goal))]

def context_sets(r,prefix,*,premium=False):
    """Position decisions NEVER borrow combined-core comparisons."""
    prefix=tuple(prefix);n=len(prefix)
    if not n:return {"All rosters (Round 1)":r}
    if premium:
        gc=group_path(prefix);c=counts(gc)
        return {"Same core/QB/TE order":r.loc[r.core_path.map(lambda p:p[:n]==gc)],
                "Same core/QB/TE counts":r.loc[r.core_path.map(lambda p:counts(p[:n])==c)],
                "Unconditional round benchmark":r}
    c=counts(prefix)
    return {"Exact RB/WR/QB/TE order":r.loc[r.path.map(lambda p:p[:n]==prefix)],
            "Same RB/WR/QB/TE counts":r.loc[r.path.map(lambda p:counts(p[:n])==c)],
            "Unconditional round benchmark":r}

def select_context(context,objective,min_support,*,allow_unconditional=True):
    conditions={k:v for k,v in context.items() if k!="Unconditional round benchmark"}
    for label,sub in conditions.items():
        if statistics(sub,objective)["Evaluated teams"]>=min_support:return label,sub
    # Preserve sparse conditional evidence rather than treating unrelated rosters as a continuation.
    for label,sub in reversed(list(conditions.items())):
        if len(sub):return label,sub
    if allow_unconditional and "Unconditional round benchmark" in context:return "Unconditional round benchmark",context["Unconditional round benchmark"]
    return next(iter(conditions.items()))

def next_table(r,prefix,objective="Finish top 2",prior=None,*,premium=False,goal=None,mode="League rate",min_support=DEFAULT_MIN):
    n=len(prefix)
    if n>=20:return pd.DataFrame()
    labels=GROUPS if premium else POSITION;pathcol="core_path" if premium else "path"
    rows=[]
    for p in labels:
        sub=r.loc[r[pathcol].map(lambda path:path[n]==p)]
        fits=any(candidate_feasible(prefix,v,goal) for v in ("RB","WR")) if p=="Core" else candidate_feasible(prefix,p,goal)
        rows.append({"Next":p,"Fits your roster":fits,**statistics(sub,objective)})
    return rank_table(pd.DataFrame(rows),mode,min_support).sort_values("Fits your roster",ascending=False,kind="stable").reset_index(drop=True)

def choose_next(r,prefix,objective="Finish top 2",prior=None,min_support=DEFAULT_MIN,*,premium=False,goal=None,mode="League rate"):
    contexts={k:goal_subset(v,goal) for k,v in context_sets(r,prefix,premium=premium).items()}
    label,sub=select_context(contexts,objective,min_support)
    label0=next(iter(contexts))
    kw=dict(premium=premium,goal=goal,mode=mode,min_support=min_support)
    return {"used":label,"n":statistics(sub,objective)["Evaluated teams"],"exact_label":label0,
            "exact":next_table(contexts[label0],prefix,objective,**kw),
            "context":next_table(sub,prefix,objective,**kw),
            "benchmark":next_table(goal_subset(r,goal),prefix,objective,**kw),
            "contexts":{k:len(v) for k,v in contexts.items()}}

def goal_context(r,prefix,objective,min_support,*,premium=False):
    return select_context(context_sets(r,prefix,premium=premium),objective,min_support,allow_unconditional=False)

def opening_table(r,n,objective="Finish top 2",mode="League rate",min_support=DEFAULT_MIN,*,premium=False):
    assert n in (1,3,5,10,20)
    v=r.copy()
    v["Opening"]=v["core_path" if premium else "path"].map(lambda p:" → ".join(p[:n]))
    return aggregate(v,["Opening"],objective,mode=mode,min_support=min_support)

def path_table(r,objective="Finish top 2",prior=None,mode="League rate",prefix=(),*,premium=False,min_support=DEFAULT_MIN):
    rows=[]
    for path,sub in r.groupby("core_path" if premium else "path",sort=False):
        wins=sub.loc[sub[outcome_col(objective)].eq(1)]
        choices=wins if len(wins) else sub
        best=choices.sort_values("total_points",ascending=False,na_position="last").iloc[0]
        rows.append({"Path":" → ".join(path),"QB rounds":", ".join(map(str,premium_rounds(path,"QB"))),
                     "TE rounds":", ".join(map(str,premium_rounds(path,"TE"))),
                     "Goal":goal_label(goal_tuple(path)) if premium else actual_label(path),
                     "Example RB/WR sequence":" · ".join(best.path),"Example draft":str(best.draft_id),"Example slot":int(best.slot),
                     **statistics(sub,objective)})
    return rank_table(pd.DataFrame(rows),mode,min_support)

def future_premium_table(r,prefix,objective="Finish top 2",prior=None,goal=None):
    r=goal_subset(r,goal);rows=[]
    for rnd in range(len(prefix)+1,21):
        row={"Round":rnd}
        for p in ("QB","TE"):
            sub=r.loc[r[f"R{rnd}"].eq(p)];s=statistics(sub,objective)
            row.update({p+" picks":len(sub),p+" share":len(sub)/len(r) if len(r) else None,
                        p+" successes":s["Successes"],p+" league wins":s["League wins"],p+" chances":s["League chances"],
                        p+" league rate":s["League rate"],p+" team rate":s["Team rate"]})
        rows.append(row)
    return pd.DataFrame(rows)

def premium_milestones(r,prefix,objective="Finish top 2",prior=None,goal=None,mode="League rate",min_support=DEFAULT_MIN):
    sub=goal_subset(r,goal);current=counts(prefix);rows=[]
    for pos in ("QB","TE"):
        for ordinal in range(current[pos]+1,int(sub[pos].max())+1 if len(sub) else 1):
            eligible=sub.loc[sub[pos].ge(ordinal)]
            choices=[]
            for rnd in range(len(prefix)+1,21):
                match=eligible.loc[eligible.path.map(lambda path:premium_rounds(path,pos)[ordinal-1]==rnd)]
                if len(match):choices.append({"Premium":f"{pos}{ordinal}","Round":rnd,**statistics(match,objective)})
            table=rank_table(pd.DataFrame(choices),mode,min_support)
            if not table.empty:rows.append(table.iloc[0].to_dict())
    return pd.DataFrame(rows)

def observed_examples(r,objective="Finish top 2",prior=None,mode="League rate",prefix=(),limit=3,*,exact=True,min_support=DEFAULT_MIN):
    table=goal_table(r,objective,prefix=prefix,mode=mode,exact=exact,min_support=min_support)
    result=[]
    # Pick an actual successful roster for each supported final structure.
    # Avoid ranking unique 20-round sequences as if they were robust strategies.
    eligible=table.loc[table["League wins"].gt(0)&table.Sample.eq("Supported")] if not table.empty else table
    for _,g in eligible.head(limit).iterrows():
        goal=tuple(int(g[p]) for p in (POSITION if exact else GROUPS))
        sub=goal_subset(r,goal)
        winners=sub.loc[sub[outcome_col(objective)].eq(1)]
        if winners.empty:continue
        best=winners.sort_values("total_points",ascending=False,na_position="last",kind="stable").iloc[0]
        key="path" if exact else "core_path"
        matching=sub.loc[sub[key].map(lambda v:v==best[key])]
        path=path_table(matching,objective,mode=mode,premium=not exact,min_support=min_support).iloc[0]
        result.append((g,path))
    return result

def round_table(r,objective="Finish top 2",mode="League rate",min_support=DEFAULT_MIN):
    rows=[]
    for rnd in range(1,21):
        for pos in POSITION:
            rows.append({"Round":rnd,"Position":pos,**statistics(r.loc[r[f"R{rnd}"].eq(pos)],objective)})
    return rank_table(pd.DataFrame(rows),mode,min_support).sort_values("Round",kind="stable").reset_index(drop=True)

def roster_filter(r,picks,excluded=(),required=()):
    """Keep actual results; never re-rank leagues after removing rosters."""
    mask=pd.Series(True,index=r.index)
    ids=pd.MultiIndex.from_frame(r[["draft_id","slot"]])
    if excluded:
        bad=pd.MultiIndex.from_frame(picks.loc[picks.player_key.isin(excluded),["draft_id","slot"]].drop_duplicates())
        mask &= ~ids.isin(bad)
    for player in required:
        good=pd.MultiIndex.from_frame(picks.loc[picks.player_key.eq(player),["draft_id","slot"]].drop_duplicates())
        mask &= ids.isin(good)
    return r.loc[mask].copy()

def player_distribution(r,picks,objective="Finish top 2",mode="League rate",min_support=DEFAULT_MIN):
    p=picks[["draft_id","slot","player_key","player","position"]].merge(r,on=["draft_id","slot"],how="inner",validate="many_to_one")
    rows=[]
    for pk,sub in p.groupby("player_key",sort=False):
        rows.append({"Player":sub.player.iloc[0],"Position":sub.position.iloc[0],"Player ID":pk,**statistics(sub,objective)})
    return rank_table(pd.DataFrame(rows),mode,min_support)

def best_rosters(r,limit=25):
    return r.loc[r.total_points.notna()].sort_values(["total_points","draft_id","slot"],ascending=[False,True,True]).head(limit)

def weekly_scoring(results,weeks,contest="All contests",positions=(1,2),include_provisional=False):
    r=filter_contest(results,contest)
    w=weeks.merge(r[["draft_id","slot","finish"]],on=["draft_id","slot"],how="inner",validate="many_to_one")
    w=w.loc[w.finish.isin(positions)&w.score_status.ne("pending adjustment")&w.points_reported.notna()].copy()
    if not include_provisional:w=w.loc[~w.alignment_status.str.contains("assum|provisional|unconfirmed",case=False,na=False)]
    return w

def distribution_summary(v,target):
    v=pd.Series(v).dropna()
    if not len(v):return dict(N=0,Minimum=None,Q1=None,Median=None,Q3=None,Maximum=None,Mean=None,**{"At/above goal":None})
    return dict(N=len(v),Minimum=float(v.min()),Q1=float(v.quantile(.25)),Median=float(v.median()),Q3=float(v.quantile(.75)),
                Maximum=float(v.max()),Mean=float(v.mean()),**{"At/above goal":float(v.ge(target).mean())})

def weekly_summary(w,target=150):
    return pd.DataFrame([{"Week":week,**distribution_summary(w.loc[w.nfl_week.eq(week),"points_reported"],target)} for week in range(1,15)])

def total_scores(results,drafts,contest="All contests"):
    # First and second known roster scores plus room-level third points (where the
    # third slot is unknown, retain supplied score but do not assign a roster).
    rr=filter_contest(results,contest)
    d=filter_contest(drafts,contest)
    src=rr.loc[rr.finish.isin([1,2])&rr.total_points.notna(),["draft_id","slot","finish","total_points"]].copy()
    src["source"]="Known room result"
    third=d.loc[d.pending_second_third.eq(0)&d.third_points.notna(),["draft_id","third_slot","third_points","third_slot_status"]].rename(columns={"third_slot":"slot","third_points":"total_points"})
    third["finish"]=3
    third["source"]="Room third-place score ("+third.third_slot_status.astype(str)+")"
    return pd.concat([src,third[src.columns]],ignore_index=True).sort_values(["draft_id","finish"])

def value_candidates(candidates,prefix,slot,slot_result,overall_result,*,min_support=DEFAULT_MIN,value_band=5,goal=None):
    """Optional user ranks only. Within the near-value band, compare supported
    position history; outside the band prioritise raw player rank, not a forecast."""
    cols={"Player","Position","Rank"}
    if not cols.issubset(candidates.columns):raise ValueError("Expected Player, Position, Rank")
    x=candidates.dropna(subset=["Player","Position","Rank"]).copy()
    x["Player"]=x.Player.astype(str).str.strip();x["Position"]=x.Position.astype(str).str.upper().str.strip();x["Rank"]=pd.to_numeric(x.Rank,errors="coerce")
    x=x.loc[x.Player.ne("")&x.Position.isin(POSITION)&x.Rank.ge(1)].drop_duplicates(["Player","Position"])
    if x.empty or len(prefix)>=20:return pd.DataFrame()
    current=overall_pick(slot,len(prefix)+1)
    x["Fits target"]=x.Position.map(lambda p:candidate_feasible(prefix,p,goal))
    best=x.loc[x["Fits target"],"Rank"].min() if x["Fits target"].any() else x.Rank.min()
    x["Pick minus rank"]=current-x.Rank
    x["Within value band"]=x.Rank.le(best+value_band)
    ctx=[]
    for p in x.Position:
        item={"Position league rate":None,"Position sample":0,"Position context":"No supported conditional evidence"}
        for result,scope in ((slot_result,"Slot"),(overall_result,"All slots")):
            if result["used"]=="Unconditional round benchmark" and prefix:continue
            t=result["context"];row=t.loc[t.Next.eq(p)]
            if len(row) and row.iloc[0]["Evaluated teams"]>=min_support and pd.notna(row.iloc[0]["League rate"]):
                z=row.iloc[0];item={"Position league rate":z["League rate"],"Position sample":z["Evaluated teams"],"Position context":scope+" · "+result["used"]};break
        ctx.append(item)
    x=pd.concat([x.reset_index(drop=True),pd.DataFrame(ctx)],axis=1)
    # If even one near-band option lacks evidence, retain rank order; don't treat
    # missing historical support as a poor player.
    close=x["Within value band"]&x["Fits target"]
    comparable=close.any() and x.loc[close,"Position league rate"].notna().all()
    x["_pos"]=x["Position league rate"].fillna(-1).where(close & comparable,-1)
    return x.sort_values(["Fits target","Within value band","_pos","Rank"],ascending=[False,False,False,True],kind="stable").drop(columns="_pos").reset_index(drop=True)
