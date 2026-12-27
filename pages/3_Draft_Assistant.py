import pandas as pd
import streamlit as st
from src import analysis as a,ui
st.title("Draft Assistant")
r,obj,mode,slot,minimum=ui.controls(ui.load(),default_slot=7,interactive=True)
same=a.at_slot(r,slot)
if "draft_prefix" not in st.session_state:st.session_state.draft_prefix=[]
if st.session_state.get("active_slot")!=slot:
    st.session_state.active_slot=slot;st.session_state.draft_prefix=[]
prefix=tuple(st.session_state.draft_prefix)
n=len(prefix);st.subheader(f"Round {n+1} · Overall pick {a.overall_pick(slot,n+1)}" if n<20 else "Draft complete")
cols=st.columns(6);c=a.counts(prefix)
for col,(label,value) in zip(cols,[("Drafted",n),("Core",c["RB"]+c["WR"]),("RB",c["RB"]),("WR",c["WR"]),("QB",c["QB"]),("TE",c["TE"])]):col.metric(label,value)
st.write(" → ".join(prefix) if prefix else "No selections yet.")
if n:
    b1,b2=st.columns(2)
    if b1.button("Undo last pick"):st.session_state.draft_prefix.pop();st.rerun()
    if b2.button("Reset draft"):st.session_state.draft_prefix=[];st.session_state[f"target_{slot}"]=None;st.rerun()
if n>=20:
    st.success(a.actual_label(prefix));st.write("Core / premium structure: "+a.goal_label(a.goal_tuple(prefix)));st.stop()
goals=sorted(set(r.exact_goal)|set(r.goal),key=lambda g:(len(g),g))
feasible=[g for g in goals if a.goal_feasible(prefix,g)]
target_key=f"target_{slot}"
if st.session_state.get(target_key) is not None and st.session_state[target_key] not in feasible:st.session_state[target_key]=None
target=st.selectbox("Optional final roster target",[None,*feasible],format_func=lambda g:"No target — explore freely" if g is None else a.goal_label(g),key=target_key)
st.subheader("Next position — RB and WR are separate")
res_slot=a.choose_next(same,prefix,obj,min_support=minimum,goal=target,mode=mode)
res_all=a.choose_next(r,prefix,obj,min_support=minimum,goal=target,mode=mode)
left,right=st.columns(2)
with left:ui.next_panel(f"Pick {slot} history",res_slot,mode)
with right:ui.next_panel("All draft slots",res_all,mode)
st.subheader("Make your selection")
for p,col in zip(a.POSITION,st.columns(4)):
    if col.button(p,disabled=not a.candidate_feasible(prefix,p,target),width="stretch"):
        st.session_state.draft_prefix.append(p);st.rerun()
st.subheader("Compare available players by your own rankings")
st.caption("Optional: rankings are user-supplied. The app compares value against the current overall pick and, within a close rank band, supported positional history. No player projection is inferred.")
source=st.file_uploader("Upload rankings CSV (Player, Position, Rank)",type="csv")
try:
    ranking=pd.read_csv(source) if source is not None else (pd.read_csv(a.DATA.parent/"rankings.csv") if (a.DATA.parent/"rankings.csv").exists() else pd.DataFrame(columns=["Player","Position","Rank"]))
    if not {"Player","Position","Rank"}.issubset(ranking.columns):raise ValueError("CSV requires Player, Position, Rank.")
    if not ranking.empty:
        chosen=st.multiselect("Available candidates",ranking.Player.dropna().unique().tolist())
        candidates=ranking[ranking.Player.isin(chosen)][["Player","Position","Rank"]]
    else:
        candidates=st.data_editor(pd.DataFrame({"Player":["","",""],"Position":[None,None,None],"Rank":[None,None,None]}),num_rows="dynamic",hide_index=True,column_config={"Position":st.column_config.SelectboxColumn(options=list(a.POSITION)),"Rank":st.column_config.NumberColumn(min_value=1,step=1)},key="candidates")
    band=st.number_input("Close-value band (ranking spots)",min_value=0,max_value=30,value=5)
    compared=a.value_candidates(candidates,prefix,slot,res_slot,res_all,min_support=minimum,value_band=band,goal=target)
    if len(compared):ui.frame(compared)
except (ValueError,TypeError) as exc:st.warning(str(exc))
st.subheader("Final roster goals and premium timing")
goal_scope=st.radio("Goal comparison scope",[f"Pick {slot}","All slots"],horizontal=True)
base=same if goal_scope==f"Pick {slot}" else r
exact_tab,core_tab=st.tabs(["RB / WR separate","Core / premium timing"])
with exact_tab:
    label,sub=a.goal_context(base,prefix,obj,minimum)
    st.caption(f"{label} · {len(sub)} observed rosters. Final goals are constrained by your current picks.")
    ui.stats_frame(a.goal_table(sub,obj,prefix=prefix,mode=mode,exact=True,min_support=minimum),mode)
    ui.display_examples(a.observed_examples(a.goal_subset(sub,target),obj,mode=mode,prefix=prefix,min_support=minimum),slot,prefix,mode)
with core_tab:
    label,sub=a.goal_context(base,prefix,obj,minimum,premium=True)
    st.caption(f"{label} · {len(sub)} observed rosters. RB and WR combine here ONLY for premium timing.")
    ui.stats_frame(a.goal_table(sub,obj,prefix=prefix,mode=mode,exact=False,min_support=minimum),mode)
    ui.display_examples(a.observed_examples(a.goal_subset(sub,target),obj,mode=mode,prefix=prefix,exact=False,min_support=minimum),slot,prefix,mode)
    st.subheader("Best observed round for each remaining QB / TE")
    ui.stats_frame(a.premium_milestones(sub,prefix,obj,goal=target,mode=mode,min_support=minimum),mode)
    st.subheader("Round-by-round premium opportunities")
    ui.frame(a.future_premium_table(sub,prefix,obj,goal=target))
