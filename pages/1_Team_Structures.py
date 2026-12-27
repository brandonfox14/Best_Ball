import streamlit as st
from src import analysis as a,ui
st.title("Team Structures")
r,obj,mode,slot,minimum=ui.controls(ui.load())
r=a.at_slot(r,slot);ui.population_caption(r,obj)
t1,t2=st.tabs(["Exact RB / WR / QB / TE","Core / QB / TE"])
with t1:
    st.subheader("Final roster composition")
    ui.stats_frame(a.goal_table(r,obj,mode=mode,exact=True,min_support=minimum),mode)
with t2:
    st.subheader("Core and premium composition")
    ui.stats_frame(a.goal_table(r,obj,mode=mode,exact=False,min_support=minimum),mode)
    st.caption("Core combines RB and WR only in this view. Example split is the most frequent split among observed successful rosters (or all rosters when none succeeded).")
