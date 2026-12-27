import streamlit as st
import pandas as pd
from src import analysis as a
from src import ui

st.set_page_config(page_title="Draft Assistant | Best Ball",layout="wide")
st.title("Draft Assistant")
r=ui.load()
dataset,objective,mode,slot,minimum=ui.controls(r,default_slot=7,interactive=True)
prior=a.base_rate(dataset,objective)
s=a.at_slot(dataset,slot)
if "draft_path" not in st.session_state:st.session_state.draft_path=[]
prefix=tuple(st.session_state.draft_path)
n=len(prefix)
st.caption(f"Pick {slot} · 20 rounds · {objective} · {prior:.1%} historical baseline. Changing slot keeps the selected positions so you can compare the same path.")
c=a.counts(prefix)
core=c["RB"]+c["WR"]
x,y,z,w=st.columns(4)
x.metric("Current pick" if n<20 else "Draft complete",f"R{n+1} · #{a.overall_pick(slot,n+1)}" if n<20 else "20 / 20")
y.metric("Core",core,help=f"{c['RB']} RB and {c['WR']} WR")
z.metric("QB",c["QB"]);w.metric("TE",c["TE"])

st.subheader("Your draft")
with st.container(border=True):
    if prefix:
        st.write(" · ".join(f"R{i} {p}" for i,p in enumerate(prefix,1)))
    else:
        st.caption("No positions selected. Choose your first pick below.")
    st.caption(f"{c['RB']} RB / {c['WR']} WR · {20-n} picks remaining")
    undo,reset=st.columns(2)
    if undo.button("Undo last pick",disabled=n==0,width="stretch"):
        st.session_state.draft_path=list(prefix[:-1]);st.rerun()
    if reset.button("Reset draft",disabled=n==0,width="stretch"):
        st.session_state.draft_path=[];st.rerun()

# Goal suggestions conditioned on the observed core order/counts.
st.subheader("Goal structure")
st.caption("Core combines RB and WR. Final goals must leave enough capacity for two RBs, three WRs, a QB and a TE.")
gslot_label,gslot=a.goal_context(s,prefix,objective,minimum)
gall_label,gall=a.goal_context(dataset,prefix,objective,minimum)
gs=a.goal_table(gslot,objective,prior,prefix,mode)
ga=a.goal_table(gall,objective,prior,prefix,mode)
lc,rc=st.columns(2)
with lc:
    st.markdown(f"**Pick {slot}**")
    st.caption(gslot_label)
    ui.frame(gs.loc[gs.Successes.gt(0)].head(3))
with rc:
    st.markdown("**All slots**")
    st.caption(gall_label)
    ui.frame(ga.loc[ga.Successes.gt(0)].head(3))
# Available targets from every observed feasible goal; not limited to sparse cohorts.
possible=a.goal_table(dataset,objective,prior,prefix,mode)
target_choices=[None,*[(int(row.Core),int(row.QB),int(row.TE)) for _,row in possible.iterrows()]]
if st.session_state.get("draft_target") not in target_choices:st.session_state.draft_target=None
goal=st.selectbox("Optional target structure",target_choices,key="draft_target",format_func=lambda g:"Explore all feasible structures" if g is None else a.goal_label(g),
                  help="When set, next-position comparisons are restricted to historical rosters with this final goal. The pick buttons also enforce its feasibility.")
if goal:
    st.caption(f"Remaining to target: {goal[0]-core} Core · {goal[1]-c['QB']} QB · {goal[2]-c['TE']} TE.")
    st.caption(f"Your remaining core picks must include at least {max(0,2-c['RB'])} RB and {max(0,3-c['WR'])} WR.")

if n<20:
    st.subheader(f"Round {n+1}: choose your position")
    choices=[p for p in a.POSITION if a.candidate_feasible(prefix,p,goal)]
    if not choices:
        st.warning("No feasible position under the selected target. Change the target or undo a pick.")
    else:
        buttons=st.columns(4)
        for i,p in enumerate(a.POSITION):
            if buttons[i].button(p,disabled=p not in choices,key=f"pick_{p}",width="stretch",type="primary" if p in ("RB","WR") else "secondary"):
                st.session_state.draft_path=list(prefix)+( [p] )
                st.rerun()
    st.subheader("Next-pick comparisons")
    views=st.tabs(["Positions: RB / WR / QB / TE","Core versus premiums"])
    for premium,view in zip((False,True),views):
        with view:
            l,rcol=st.columns(2)
            for col,cohort,label in ((l,s,f"Current overall pick #{a.overall_pick(slot,n+1)}"),(rcol,dataset,f"Round {n+1} across all draft slots")):
                result=a.choose_next(cohort,prefix,objective,prior,minimum,premium=premium,goal=goal,mode=mode)
                with col:
                    ui.next_panel(label,result)
    st.caption("The exact path comparison is always retained when a broader cohort is used. A blank success rate means no resolved observations. Core comparison does not choose between an RB and WR; use the individual-position tab for that.")

    st.subheader("When to draft quarterbacks and tight ends")
    # Timing should only use cohorts at the same premium/core count state, not unconditional paths.
    timing_scope=st.radio("Timing sample",[f"Pick {slot}","All slots"],horizontal=True,index=0)
    base=s if timing_scope==f"Pick {slot}" else dataset
    base=a.goal_subset(base,goal)
    timing_label,timing_cohort=a.goal_context(base,prefix,objective,minimum)
    st.caption(f"{timing_label} · {len(timing_cohort)} matching rosters. Future shares describe what these rosters actually selected in each round.")
    if len(timing_cohort):
        timing=a.future_premium_table(timing_cohort,prefix,objective,prior)
        timing.insert(1,"Overall pick",[a.overall_pick(slot,int(round_)) for round_ in timing.Round])
        st.line_chart(timing.set_index("Round")[["QB share","TE share"]])
        ui.frame(timing)
        st.markdown("**Most successful remaining premium rounds**")
        st.caption("Each QB/TE ordinal is ranked independently, so use the path examples below for a complete observed sequence.")
        milestones=a.premium_milestones(timing_cohort,prefix,objective,prior,mode=mode)
        if not milestones.empty:milestones.insert(2,"Overall pick",[a.overall_pick(slot,int(r)) for r in milestones.Round])
        ui.frame(milestones)
        st.markdown("**Example historical paths for the leading compatible goals**")
        ui.display_examples(a.observed_examples(timing_cohort,objective,prior,mode,prefix),slot if timing_scope==f"Pick {slot}" else None,prefix)
    else:
        st.info("No matching premium-timing paths in this sample. Try all slots or clear the goal filter.")
else:
    st.success(f"Completed roster: {a.actual_label(prefix)}")
    if not a.lineup_feasible(prefix):st.error("This roster cannot fill all required lineup positions.")
    for name,cohort in [(f"Pick {slot}",s),("All slots",dataset)]:
        contexts=a.context_sets(cohort,prefix)
        rows=[]
        for label,rows_ in contexts.items():
            if label=="Any order at this round":continue
            rows.append({"Comparison":label,**a.statistics(rows_,objective,prior)})
        st.markdown(f"**{name}: completed roster comparisons**")
        ui.frame(pd.DataFrame(rows))
