import streamlit as st
from src import analysis as a,ui
st.title("Round Position Results")
r,obj,mode,slot,minimum=ui.controls(ui.load())
r=a.at_slot(r,slot);ui.population_caption(r,obj)
t=a.round_table(r,obj,mode,minimum)
st.subheader(f"{mode} by round and position")
st.line_chart(t.pivot(index="Round",columns="Position",values=mode))
st.caption("The chart shows all observations; inspect sample support and capped denominators in the table before drawing conclusions.")
ui.stats_frame(t,mode,height=650)
rnd=st.selectbox("Inspect round",list(range(1,21)))
pos=st.selectbox("Position",a.POSITION)
sub=r.loc[r[f"R{rnd}"].eq(pos)]
st.subheader(f"Round {rnd} — {pos} — best scoring rosters")
ui.roster_detail(sub,ui.tables()["picks"],key=f"round_{rnd}_{pos}")
