import streamlit as st
from src import analysis as a,ui
st.title("Structures by Draft")
r,obj,mode,slot,minimum=ui.controls(ui.load())
r=a.at_slot(r,slot);ui.population_caption(r,obj)
n=st.radio("Opening length",[1,3,5,10],format_func=lambda x:f"First {x} pick"+("s" if x>1 else ""),horizontal=True)
tab1,tab2=st.tabs(["Exact position strategy","Core / premium timing"])
for tab,premium in [(tab1,False),(tab2,True)]:
    with tab:
        opening=a.opening_table(r,n,obj,mode,minimum,premium=premium)
        ui.stats_frame(opening,mode,height=390)
        options=["All openings",*opening.Opening.tolist()]
        chosen=st.selectbox("Filter to opening",options,key=f"opening_{premium}_{n}")
        sub=r if chosen=="All openings" else r.loc[r["core_path" if premium else "path"].map(lambda p:" → ".join(p[:n])==chosen)]
        st.subheader("Final team structure")
        ui.stats_frame(a.goal_table(sub,obj,mode=mode,exact=not premium,min_support=minimum),mode)
        st.subheader("Top 3 successful final structures and example draft paths")
        ui.display_examples(a.observed_examples(sub,obj,mode=mode,exact=not premium,min_support=minimum),slot,mode=mode)
        if premium:
            st.subheader("Premium timing by round")
            ui.frame(a.future_premium_table(sub,(),obj))
        with st.expander("Best scoring rosters and full draft"):
            ui.roster_detail(sub,ui.tables()["picks"],key=f"structure_{premium}")
