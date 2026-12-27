import streamlit as st
from src import analysis as a,ui
st.title("Draft Position Breakdown")
r,obj,mode,_,minimum=ui.controls(ui.results(),slot=False)
ui.population_caption(r,obj)
t=a.aggregate(r,["slot"],obj,mode=mode,min_support=minimum).sort_values("slot")
st.bar_chart(t.set_index("slot")[["First","Second","Third"]],stack=False)
event=ui.stats_frame(t,mode,key="slot_table",select=True)
row=event.selection.rows[0] if event is not None and event.selection.rows else 0
slot=st.selectbox("Inspect draft slot",list(range(1,13)),index=int(t.iloc[min(row,len(t)-1)].slot)-1,key=f"slot_detail_{row}")
st.subheader(f"Pick {slot} — highest reported total points")
ui.roster_detail(a.at_slot(r,slot),ui.tables()["picks"],key=f"slot_rosters_{slot}",limit=50)
st.caption("Third-place counts use the reported or estimated identities. Unidentified third-place scores do not assign a placement to an arbitrary draft slot.")
